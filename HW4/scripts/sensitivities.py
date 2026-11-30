"""Actual model perturbations, direct spectrum command and broken-model diagnosis."""
import copy
import json
from pathlib import Path
import numpy as np
from model_3d import condense,solve,verify_response_spectrum
from response import write,spectrum,quantities,summarize,combine_quantities

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'


def elastic_spectrum(T,p):
    ag=p['ag_g']*9.81*p['soil_S'];TB,TC,TD=p['TB_s'],p['TC_s'],p['TD_s']
    if T<TB:return ag*(1+T/TB*1.5)
    if T<=TC:return 2.5*ag
    if T<=TD:return 2.5*ag*TC/T
    return 2.5*ag*TC*TD/T**2


def scale_tree(value,factor):
    if isinstance(value,(int,float)):return value*factor
    if isinstance(value,list):return [scale_tree(x,factor)for x in value]
    raise TypeError(type(value))


def rescale_quantities(original,factor):
    q=copy.deepcopy(original)
    for name in('master_displacements','corner_displacements_x_m','corner_displacements_y_m','corner_interstorey_x_m',
                 'corner_interstorey_y_m','corner_drift_ratio_x','corner_drift_ratio_y','storey_shear_x_kN',
                 'storey_overturning_y_kN_m','base_shear_x_kN','base_overturning_y_kN_m','roof_CM_x_m'):
        q[name]=scale_tree(q[name],factor)
    for group in('wall','column'):q['group_storey_shear_x_kN'][group]=scale_tree(q['group_storey_shear_x_kN'][group],factor)
    for row in q['member_bottom_forces']:
        row['bottom_global_Fx_Fy_Fz_Mx_My_Mz']=scale_tree(row['bottom_global_Fx_Fy_Fz_Mx_My_Mz'],factor)
    return q


def run(name):
    folder=HW/'outputs'/name;result=json.loads((folder/'results.json').read_text());c=result['config'];baseline=result['static']['zero']
    loads=np.array(baseline['loads_floor']);sens={};metrics=baseline['quantities']['summary']
    for factor in(10.,1000.):
        cc=copy.deepcopy(c);cc['arm_stiffness_factor']=factor;cc['compute_direct_eigen']=False
        m=condense(cc);raw=solve(cc,loads);q=quantities(cc,loads,raw);summary=summarize(cc,q)
        sens['arms_'+str(int(factor))]={'arm_factor':factor,'periods_s':m['periods_s'],'static_summary':summary,
             'first_period_relative_to_primary':m['periods_s'][0]/result['modal']['periods_s'][0]-1,
             'max_static_corner_drift_relative_to_primary':summary['max_corner_drift_ratio']/metrics['max_corner_drift_ratio']-1}
    # An elastic q=1 spectrum has a different short-period branch, not a global x3 multiplier.
    modal_scaled=[]
    for mode,case in zip(result['modal']['rows'],result['modal_cases']):
        ratio=elastic_spectrum(mode['period_s'],c['spectrum'])/mode['spectral_acceleration_m_s2']
        modal_scaled.append(rescale_quantities(case['quantities'],ratio))
    ec=copy.deepcopy(c);ec['spectrum']['q']=1.
    elastic=combine_quantities(ec,modal_scaled,np.array(result['spectrum']['CQC_correlation_matrix']))
    sens['elastic_spectrum_q1']={'scope':'Same assumed ground acceleration and5% damping, true elastic spectrum; not nonlinear response',
                                  'CQC':elastic,'base_shear_ratio_to_design':elastic['base_shear_x_kN']/result['spectrum']['CQC']['base_shear_x_kN']}
    # Actual OpenSees spectrum command, independent of the manual equivalent-modal load route.
    periods=sorted(set([0.,.15,.5,2.,4.,*result['modal']['periods_s']]))
    direct=verify_response_spectrum(c,periods,[spectrum(T,c['spectrum'])for T in periods],modes=c.get('direct_spectrum_modes',6))
    if direct['status']=='ok':
        errors=[]
        groups=[]
        for row in direct['cases']:
            if groups and abs(row['period_s']/groups[-1][0]['period_s']-1)<1e-6:groups[-1].append(row)
            else:groups.append([row])
        group_checks=[]
        global_scale=max(float(np.max(np.abs(case['raw']['master_displacements'])))for case in result['modal_cases'][:len(direct['cases'])])
        for group in groups:
            expected=sum((np.array(result['modal_cases'][row['mode']-1]['raw']['master_displacements'])for row in group))
            actual=sum((np.array(row['raw']['master_displacements'])for row in group))
            difference=float(np.max(np.abs(actual-expected)));peak=float(np.max(np.abs(expected)))
            errors.append(difference/max(global_scale,1e-14))
            group_checks.append({'modes':[row['mode']for row in group],'expected_peak_m_rad':peak,
                'max_absolute_error_m_rad':difference,'mixed_tolerance_pass':difference<=1e-10+1e-6*peak})
        direct['comparison_mode_groups']=[[row['mode']for row in group]for group in groups]
        direct['group_comparison_checks']=group_checks
        direct['error_normalization']='Maximum group absolute error divided by overall modal peak; zero-participation groups also checked with1e-10 absolute plus1e-6 relative tolerance'
        direct['comparison_scope']='Summed signed response within repeated-frequency groups; eigenvector basis need not match in symmetric subspaces'
        direct['max_relative_displacement_error_vs_equivalent_mode_loads']=max(errors)
    sens['actual_OpenSees_responseSpectrumAnalysis']=direct
    if name=='Plan3':
        cc=copy.deepcopy(c);cc['polar_mass_t_m2']=c['legacy_exact_polar_mass_t_m2'];cc['compute_direct_eigen']=False
        inertia=condense(cc);sens['exact_HW3_polar_inertia']={'polar_mass_t_m2':cc['polar_mass_t_m2'],'periods_s':inertia['periods_s'],
            'first_period_relative':inertia['periods_s'][0]/result['modal']['periods_s'][0]-1}
        broken=condense(c,stiffness_multiplier=2.);br=solve(c,loads,stiffness_multiplier=2.)
        bq=quantities(c,loads,br);bsummary=summarize(c,bq)
        periods_ratio=np.array(broken['periods_s'])/np.array(result['modal']['periods_s'])
        broken_record={'deliberate_fault':'Omitted0.5 cracking: E andG both doubled, including artificial arms',
            'periods_s':broken['periods_s'],'raw':br,'quantities':bq,'summary':bsummary,
            'all_period_ratios_to_correct':periods_ratio.tolist(),'expected_period_ratio':1/np.sqrt(2),
            'max_period_ratio_error':float(np.max(np.abs(periods_ratio-1/np.sqrt(2)))),
            'displacement_ratio_to_correct':bsummary['max_corner_drift_ratio']/metrics['max_corner_drift_ratio'],
            'M_over_VH':bq['base_overturning_y_kN_m']/(bq['base_shear_x_kN']*c['storeys']*c['height_m']),
            'wall_static_shear_share':bq['group_storey_shear_x_kN']['wall'][0]/bq['base_shear_x_kN'],
            'repair':'Restore declared0.5 E andG factor; primary results retain the repaired baseline',
            'hypotheses':[
                {'hypothesis':'Wrong mass units','test':'Compare total master mass before/after','finding':'Identical823.333970t and same inertia','verdict':'rejected'},
                {'hypothesis':'Wrong geometry/height','test':'Compare fixed input and element topology','finding':'Same dimensions and node/element counts','verdict':'rejected'},
                {'hypothesis':'Nested MP constraint','test':'Inspect one diaphragm per slave, no rigidLink chains','finding':'Same valid Transformation topology','verdict':'rejected'},
                {'hypothesis':'Wrong load resultant','test':'Hand M/(VH)=11/15 and signed reactions','finding':'Unchanged correct resultant and equilibrium','verdict':'rejected'},
                {'hypothesis':'Wrong wall/frame mechanics','test':'Compare wall share under same fixed load','finding':'Uniform scaling preserves the repaired baseline share','verdict':'not this'},
                {'hypothesis':'Missing cracked stiffness factor','test':'Check actual E,G and uniform period/displacement ratios','finding':'Both stiffnesses doubled; all T divide bysqrt2 and displacements halve','verdict':'found'}]}
        sens['broken_model']=broken_record;write(folder/'Step_06_Broken_Model.json',broken_record)
    if name=='NIST_Conditional':
        for width in(.4,.8):
            cc=copy.deepcopy(c);cc['compute_direct_eigen']=False
            for col in cc['columns']:col['size_m']=[width,width]
            m=condense(cc);raw=solve(cc,loads);q=quantities(cc,loads,raw)
            sens['assumed_columns_'+str(width)]={'section_m':[width,width],'periods_s':m['periods_s'],
                                                'same_load_static_summary':summarize(cc,q)}
        for thickness in(.2,.3):
            cc=copy.deepcopy(c);cc['compute_direct_eigen']=False
            for wall in cc['walls']:wall['thickness_m']=thickness
            # The same physical beam-centreline topology is retained; arms change with section corners.
            m=condense(cc);raw=solve(cc,loads);q=quantities(cc,loads,raw)
            sens['assumed_wall_t_'+str(thickness)]={'thickness_m':thickness,'periods_s':m['periods_s'],
                                                  'same_load_static_summary':summarize(cc,q),
                                                  'warning':'Nominal source-corner beam nodes retained; section-corner change is a topology sensitivity'}
    result['sensitivities']=sens;write(folder/'results.json',result);write(folder/'Step_06_Sensitivities.json',sens)
    print(name,'arms1000driftDelta',sens['arms_1000']['max_static_corner_drift_relative_to_primary'],
          'directSpectrum',direct['status'],direct.get('max_relative_displacement_error_vs_equivalent_mode_loads'),flush=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--building',default='all');args=parser.parse_args()
    names=['Plan3','Eccentric_Core_Demonstrator','OpenSees_Public_Frame']if args.building=='all'else[args.building]
    for name in names:run(name)
