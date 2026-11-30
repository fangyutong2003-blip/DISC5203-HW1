"""Check the retained HW3 hand matrix and explain isolated load-split limits."""
import copy
import json
from pathlib import Path
import numpy as np
from model_3d import condense,solve
from response import write

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'


def main():
    c=json.loads((HW/'inputs/Plan3.json').read_text());r=json.loads((HW/'outputs/Plan3/results.json').read_text())
    single=copy.deepcopy(c);single['storeys']=1;single['compute_direct_eigen']=False
    actual=condense(single,include_frames=False)
    hand=np.array(c['legacy_HW3_K_about_CM'])*c['cracked_factor']
    torsion=0.
    G=c['E_kN_m2']*c['cracked_factor']/(2*(1+c['nu']))
    for w in c['walls']:
        a,b=w['length_m'],w['thickness_m'];ratio=b/a
        J=a*b**3*(1/3-.21*ratio*(1-ratio**4/12))
        torsion+=G*J/c['height_m']
    hand[2,2]+=torsion
    error=float(np.max(np.abs(np.array(actual['stiffness'])-hand))/np.max(np.abs(hand)))
    nc=copy.deepcopy(c);nc['beams']=[];nc['compute_direct_eigen']=False
    kw=np.array(condense(nc,include_frames=False)['stiffness'])
    kf=np.array(condense(nc,include_walls=False)['stiffness'])
    ka=np.array(condense(nc)['stiffness'])
    loads=np.array(r['static']['zero']['loads_floor']);q=np.linalg.solve(kw+kf,loads.ravel())
    direct=solve(nc,loads);predicted_wall_force=(kw@q).reshape(-1,3)[:,0].sum()
    direct_wall_force=-sum(e['global_end_forces12'][0]for e in direct['member_forces']if e['group']=='wall'and e['storey']==1)
    record={'scope':'Independent retained-hand-matrix check and a controlled compatibility experiment; full physical beam topology unchanged',
        'single_storey_hand_prediction':'0.5 times retained HW3 wall-only K plus sum(GJ/H) in rotational diagonal, no frame columns',
        'one_storey_hand_K':hand.tolist(),'one_storey_actual_K':actual['stiffness'],
        'intrinsic_torsion_added_kN_m':torsion,'single_storey_relative_K_error':error,
        'no_beam_additive_matrix_relative_error':float(np.max(np.abs(ka-kw-kf))/np.max(np.abs(ka))),
        'no_beam_compatible_wall_share_prediction':float(predicted_wall_force/loads[:,0].sum()),
        'no_beam_actual_wall_share':float(direct_wall_force/loads[:,0].sum()),
        'no_beam_predicted_displacement_relative_error':float(np.max(np.abs(q.reshape(-1,3)-direct['master_displacements']))/np.max(np.abs(q))),
        'full_model_wall_share':r['validations']['full_static_wall_base_share'],
        'isolated_scalar_roof_compliance_share':r['validations']['hand_roof_compliance_core_share'],
        'interpretation':'Without coupling beams, independently condensed wall and column stiffness matrices add and predict the observed share. In the real model beams share massless vertical/rocking DOFs with wall arms and columns; eliminating those DOFs changes both mechanisms. Condensation does not commute with subsystem addition. Isolated scalar roof compliances are not a matched prediction of that connected model.',
        'passed':error<1e-6}
    record['passed'] &= record['no_beam_additive_matrix_relative_error']<1e-6 and record['no_beam_predicted_displacement_relative_error']<1e-6
    write(HW/'outputs/Plan3/Step_07_Compatibility_Diagnostic.json',record)
    print(json.dumps({k:v for k,v in record.items()if 'K'not in k},indent=2))
    if not record['passed']:raise SystemExit('Compatibility diagnostic failed')


if __name__=='__main__':main()
