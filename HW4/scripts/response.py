"""One signed-quantity route for static and per-mode spatial FE responses."""
import argparse
import copy
from datetime import datetime,timezone
import json
from pathlib import Path
import numpy as np
from model_3d import condense, solve, solve_gravity

ROOT=Path(__file__).resolve().parents[2]
HW=ROOT/'HW4'


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')


def spectrum(T,p,q=None):
    """Assumed EC8-shaped reduced design acceleration in m/s2, not a site hazard."""
    q=p['q']if q is None else q;ag=p['ag_g']*p['g_m_s2'];S=p['soil_S']
    TB,TC,TD=p['TB_s'],p['TC_s'],p['TD_s']
    if T<TB:value=ag*S*(2/3+T/TB*(2.5/q-2/3))
    elif T<=TC:value=ag*S*2.5/q
    elif T<=TD:value=max(ag*S*2.5/q*TC/T,p['beta']*ag)
    else:value=max(ag*S*2.5/q*TC*TD/T**2,p['beta']*ag)
    return float(value)


def correlation(periods,xi):
    w=2*np.pi/np.asarray(periods);r=w[None,:]/w[:,None]
    rho=8*xi**2*(1+r)*r**1.5/((1-r*r)**2+4*xi**2*r*(1+r)**2)
    return (rho+rho.T)/2


def combine(array,rho):
    a=np.asarray(array,dtype=float)
    # A covariance square root avoids cancellation for exactly repeated modes.
    eigenvalues,vectors=np.linalg.eigh((rho+rho.T)/2)
    threshold=1e-14*max(1.,float(eigenvalues.max()))
    if eigenvalues.min() < -threshold:raise ValueError('Non-PSD modal correlation')
    eigenvalues=np.where(eigenvalues>threshold,eigenvalues,0.)
    transformed=np.sqrt(eigenvalues)[:,None]*(vectors.T@a.reshape(len(a),-1))
    return np.linalg.norm(transformed,axis=0).reshape(a.shape[1:])


def quantities(config,loads,raw):
    """Signed forces and corner *differences* first; no envelope arithmetic."""
    q=np.asarray(raw['master_displacements']);F=np.asarray(loads);n=config['storeys'];h=config['height_m'];cm=config['CM_m']
    corners=config.get('outline_corners_m')
    if corners is None:
        x0,y0,x1,y1=config['bounds_m'];corners=[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
    corners=np.asarray(corners);dx=corners[:,0]-cm[0];dy=corners[:,1]-cm[1]
    ux=q[:,0,None]-q[:,2,None]*dy[None,:];uy=q[:,1,None]+q[:,2,None]*dx[None,:]
    dux=np.diff(np.vstack([np.zeros((1,len(corners))),ux]),axis=0)
    duy=np.diff(np.vstack([np.zeros((1,len(corners))),uy]),axis=0)
    shear=np.flip(np.cumsum(np.flip(F[:,0])))
    elevations=h*np.arange(1,n+1);cut=h*np.arange(n)
    moments=np.array([np.sum(F[i:,0]*(elevations[i:]-cut[i]))for i in range(n)])
    groups={group:[0.]*n for group in('wall','column')}
    member=[]
    for row in raw['member_forces']:
        i=row['storey']-1;forces=np.array(row['global_end_forces12']);groups[row['group']][i]-=float(forces[0])
        member.append({'id':row['id'],'storey':row['storey'],'group':row['group'],
                       'bottom_global_Fx_Fy_Fz_Mx_My_Mz':forces[:6].tolist()})
    reactions=raw['base_reactions'];V=-sum(r['reaction'][0]for r in reactions)
    My=-sum(r['reaction'][4]-(r['xyz'][0]-cm[0])*r['reaction'][2]for r in reactions)
    return {'master_displacements':q.tolist(),'corner_coordinates_m':corners.tolist(),
        'corner_displacements_x_m':ux.tolist(),'corner_displacements_y_m':uy.tolist(),
        'corner_interstorey_x_m':dux.tolist(),'corner_interstorey_y_m':duy.tolist(),
        'corner_drift_ratio_x':(dux/h).tolist(),'corner_drift_ratio_y':(duy/h).tolist(),
        'storey_shear_x_kN':shear.tolist(),'storey_overturning_y_kN_m':moments.tolist(),
        'group_storey_shear_x_kN':groups,'base_shear_x_kN':float(V),'base_overturning_y_kN_m':float(My),
        'roof_CM_x_m':float(q[-1,0]),'member_bottom_forces':member,
        'floor_acceleration':None,'floor_acceleration_status':'Excluded by assignment scope: no time-history acceleration output claimed'}


def summarize(config,values,nonnegative=False):
    drift=np.abs(np.asarray(values['corner_drift_ratio_x']));coordinates=np.asarray(values['corner_coordinates_m'])
    y=coordinates[:,1];lower=np.isclose(y,y.min());upper=np.isclose(y,y.max())
    edge=np.column_stack([drift[:,lower].max(axis=1),drift[:,upper].max(axis=1)])
    eta=2*edge.max(axis=1)/np.maximum(edge.sum(axis=1),1e-30)
    i,j=np.unravel_index(np.argmax(drift),drift.shape)
    return {'base_shear_kN':abs(values['base_shear_x_kN']),'base_overturning_kN_m':abs(values['base_overturning_y_kN_m']),
            'roof_CM_x_mm':abs(values['roof_CM_x_m'])*1000,'max_corner_drift_ratio':float(drift[i,j]),
            'governing_drift_storey':int(i+1),'governing_corner_xy_m':coordinates[j].tolist(),
            'edge_drift_ratios':edge.tolist(),'torsion_ratio_by_storey':eta.tolist(),'max_torsion_ratio':float(eta.max()),
            'torsion_interpretation':'Combined scalar edge envelopes, not simultaneous peaks'if nonnegative else 'Absolute edge drifts of one signed static case',
            'damage_reduction_nu':.5,'q_scaled_max_corner_drift_ratio':float(drift[i,j]*config['spectrum']['q']),
            'nu_times_q_scaled_drift_ratio':float(.5*config['spectrum']['q']*drift[i,j])}


def modal_table(config,model):
    M=np.asarray(model['mass_diagonal']);phi=np.asarray(model['modes']);n=config['storeys'];Mx=config['mass_per_floor_t']*n
    rx=np.tile([1,0,0],n);ry=np.tile([0,1,0],n);rz=np.tile([0,0,1],n)
    gam=phi.T@(M*rx);mx=gam**2/Mx;my=(phi.T@(M*ry))**2/Mx
    inertia=config['polar_mass_t_m2']*n;mt=(phi.T@(M*rz))**2/inertia
    rows=[]
    for j,T in enumerate(model['periods_s']):
        fractions=np.sum((M[:,None]*phi**2).reshape(n,3,-1),axis=0)[:,j]
        rows.append({'mode':j+1,'period_s':T,'participation_factor_x':float(gam[j]),'effective_mass_x_fraction':float(mx[j]),
            'cumulative_x_fraction':float(mx[:j+1].sum()),'effective_mass_y_fraction':float(my[j]),
            'effective_rotational_fraction':float(mt[j]),'modal_kinetic_ux_uy_rz_fractions':fractions.tolist(),
            'dominant_kinetic_coordinate':['x','y','torsion'][int(np.argmax(fractions))],
            'spectral_acceleration_m_s2':spectrum(T,config['spectrum'])})
    return {'eigenvalues':model['eigenvalues'],'periods_s':model['periods_s'],'vectors':model['modes'],
            'mass_participation_x':mx.tolist(),'cumulative_mass_x':np.cumsum(mx).tolist(),'participation_factor_x':gam.tolist(),
            'modes_to_90_percent_x':int(np.searchsorted(np.cumsum(mx),.9)+1),'rows':rows}


def isolated_frame_config(config):
    """Remove beam islands whose only supports disappear in a frame-only test."""
    result=copy.deepcopy(config)
    key=lambda p:tuple(np.round(p,8))
    reached={key(c['centre_m'])for c in config['columns']}
    while True:
        before=len(reached)
        for b in config['beams']:
            a,z=key(b['start_m']),key(b['end_m'])
            if a in reached or z in reached:reached.update([a,z])
        if len(reached)==before:break
    result['beams']=[b for b in config['beams']if key(b['start_m'])in reached]
    return result


def combine_quantities(config,cases,rho):
    out={'corner_coordinates_m':cases[0]['corner_coordinates_m']}
    keys=['master_displacements','corner_displacements_x_m','corner_displacements_y_m','corner_interstorey_x_m',
          'corner_interstorey_y_m','corner_drift_ratio_x','corner_drift_ratio_y','storey_shear_x_kN',
          'storey_overturning_y_kN_m','base_shear_x_kN','base_overturning_y_kN_m','roof_CM_x_m']
    for key in keys:
        out[key]=combine([row[key]for row in cases],rho).tolist()
    out['group_storey_shear_x_kN']={g:combine([row['group_storey_shear_x_kN'][g]for row in cases],rho).tolist()for g in('wall','column')}
    members=[]
    for i,row in enumerate(cases[0]['member_bottom_forces']):
        members.append({k:v for k,v in row.items()if k!='bottom_global_Fx_Fy_Fz_Mx_My_Mz'}|{
            'bottom_global_Fx_Fy_Fz_Mx_My_Mz':combine([q['member_bottom_forces'][i]['bottom_global_Fx_Fy_Fz_Mx_My_Mz']for q in cases],rho).tolist()})
    out['member_bottom_forces']=members;out['floor_acceleration']=None
    out['floor_acceleration_status']='Excluded by assignment scope; no time axis or actual floor-acceleration history'
    out['summary']=summarize(config,out,True)
    return out


def run_building(config):
    n=config['storeys'];h=config['height_m'];out=HW/'outputs'/config['id'];out.mkdir(parents=True,exist_ok=True)
    model=condense(config);write(out/'Step_02_Condensed_Model.json',model);modal=modal_table(config,model)
    governing=int(np.argmax(modal['mass_participation_x']));Tx=modal['periods_s'][governing]
    V=spectrum(Tx,config['spectrum'])*config['mass_per_floor_t']*n*config['spectrum']['lambda']
    z=h*np.arange(1,n+1);forces=V*z/z.sum();static={}
    for label,offset in(('zero',0.),('plus',.05*config['By_m']),('minus',-.05*config['By_m'])):
        loads=np.column_stack([forces,np.zeros(n),-offset*forces]);raw=solve(config,loads)
        values=quantities(config,loads,raw);values['summary']=summarize(config,values)
        static[label]={'accidental_y_offset_m':offset,'loads_floor':loads.tolist(),'raw':raw,'quantities':values}
    write(out/'Step_03_Static_Responses.json',static)
    modal_cases=[];M=np.array(model['mass_diagonal']);phi=np.array(model['modes'])
    for j,T in enumerate(modal['periods_s']):
        loads=M*phi[:,j]*modal['participation_factor_x'][j]*spectrum(T,config['spectrum']);loads=loads.reshape(n,3)
        raw=solve(config,loads);values=quantities(config,loads,raw)
        modal_cases.append({'mode':j+1,'loads_floor':loads.tolist(),'raw':raw,'quantities':values})
    rho=correlation(modal['periods_s'],config['spectrum']['damping_ratio']);signed=[q['quantities']for q in modal_cases]
    rsa={name:combine_quantities(config,signed,matrix)for name,matrix in(('CQC',rho),('SRSS',np.eye(3*n)))}
    per_floor=combine([row['loads_floor']for row in modal_cases],rho)
    shortcut=float(per_floor[:,0].sum());correct=rsa['CQC']['base_shear_x_kN']
    rsa['force_first_shortcut']={'wrong_base_shear_kN':shortcut,'correct_base_shear_kN':correct,
        'relative_error':shortcut/correct-1,'interpretation':'Wrong: modal floor forces combined before signed vertical summation. Error belongs to this building, not the lecture reference29%.'}
    rsa['CQC_correlation_matrix']=rho.tolist()
    cutoff=modal['modes_to_90_percent_x'];truncated=combine_quantities(config,signed[:cutoff],rho[:cutoff,:cutoff])
    rsa['modes_at_90_percent']=truncated
    rsa['modal_convergence']={'modes_retained':3*n,'modes_to_90_percent':cutoff,
        'full_vs_90_mass_base_shear_relative':correct/truncated['base_shear_x_kN']-1,
        'full_vs_90_mass_max_drift_relative':rsa['CQC']['summary']['max_corner_drift_ratio']/truncated['summary']['max_corner_drift_ratio']-1}
    q=np.array(static['zero']['raw']['master_displacements']).ravel();f=np.array(static['zero']['loads_floor']).ravel()
    K=np.array(model['stiffness']);TR=2*np.pi*np.sqrt(np.sum(M*q*q)/(f@q))
    reactions=static['zero']['raw']['base_reactions'];rawstatic=static['zero']['quantities']
    gravity=solve_gravity(config)
    imbalance=abs(sum(r['reaction'][2]for r in gravity['base_reactions'])-gravity['applied_downward_load_kN'])/gravity['applied_downward_load_kN']
    roof=np.zeros((n,3));roof[-1,0]=1
    core=solve(config,roof,include_frames=False)if config['walls']else None
    fc=isolated_frame_config(config);frame=solve(fc,roof,include_walls=False)
    dc=core['master_displacements'][-1][0]if core else None;df=frame['master_displacements'][-1][0]
    split=(1/dc)/(1/dc+1/df)if dc else 0.
    static_wall=rawstatic['group_storey_shear_x_kN']['wall'][0]/rawstatic['base_shear_x_kN']
    rsa_wall=rsa['CQC']['group_storey_shear_x_kN']['wall'][0]/correct
    checks={'source_status':config['status'],'mass_total_t':config['mass_per_floor_t']*n,
        'mass_from_FE_master_assignment_t':sum(m[0]for m in model['metadata']['master_mass_vectors']),
        'static_base_shear_relative_error':abs(rawstatic['base_shear_x_kN']/V-1),
        'static_M_over_VH':rawstatic['base_overturning_y_kN_m']/(rawstatic['base_shear_x_kN']*n*h),
        'hand_static_M_over_VH':(2*n+1)/(3*n),'coupled_Rayleigh_period_s':float(TR),
        'Rayleigh_vs_first_period_relative':float(TR/modal['periods_s'][0]-1),
        'Rayleigh_vs_dominant_x_period_relative':float(TR/Tx-1),
        'Rayleigh_energy_relative_error':float(abs(q@K@q/(f@q)-1)),
        'empirical_period_screens_s':[.05*(n*h)**.75,.075*(n*h)**.75],
        'gravity_reaction_relative_error':imbalance,'gravity_applied_G_plus_Q_kN':gravity['applied_downward_load_kN'],
        'mass_definition':'Inherited8.75kN/m2/g, distinct from member gravity accounting',
        'roof_unit_core_only_displacement_m':dc,'roof_unit_frame_only_displacement_m':df,
        'frame_only_test_beam_islands_removed':len(config['beams'])-len(fc['beams']),
        'hand_roof_compliance_core_share':split,'full_static_wall_base_share':static_wall,
        'CQC_wall_peak_over_total_peak':rsa_wall,
        'split_limit':'Roof-compliance estimate qualitative for multi-storey interaction; group CQC peaks are not additive'}
    result={'building':config['id'],'config':config,'prepared_utc':datetime.now(timezone.utc).isoformat(),
        'scope':'Actual continuous 3D elastic FE, x-only assumed earthquake; no time history or nonlinear capacity',
        'condensed':model,'modal':modal,'static':static,'spectrum':rsa,'modal_cases':modal_cases,
        'gravity':gravity,'validations':checks,'static_reference':{'dominant_x_mode':governing+1,'period_s':Tx,'base_shear_kN':V,
        'base_shear_over_weight':V/(config['mass_per_floor_t']*n*9.81),'period_rule':'Dominant x-effective-mass mode; all coupled modes retained for RSA'}}
    write(out/'Step_04_Modal_Spectrum_Responses.json',{'modal_cases':modal_cases,'spectrum':rsa})
    write(out/'results.json',result)
    for label,row in static.items(): print(config['id'],'STATIC',label,row['quantities']['summary'],flush=True)
    print(config['id'],'CQC',rsa['CQC']['summary'],flush=True)
    print(config['id'],'MASS',checks['mass_total_t'],'T1',modal['periods_s'][0],'Tx',Tx,'Rayleigh',TR,'modes90x',cutoff,
          'V/W',result['static_reference']['base_shear_over_weight'],'M/VH',checks['static_M_over_VH'],
          'gravitybalance',imbalance,'reactions',checks['static_base_shear_relative_error'],flush=True)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--building',default='all');args=parser.parse_args()
    names=['Plan3','Eccentric_Core_Demonstrator','OpenSees_Public_Frame']if args.building=='all'else[args.building]
    for name in names:
        config=json.loads((HW/'inputs'/f'{name}.json').read_text(encoding='utf-8'));run_building(config)


if __name__=='__main__':main()
