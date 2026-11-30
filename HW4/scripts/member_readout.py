"""Read member demands and a qualified stability diagnostic from results.json."""
import json
from pathlib import Path
import numpy as np
from response import write

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'


def main():
    lines=['# Step 07 - Member forces, gravity and stability interpretation','',
           'All demands below are read from each building results.json. CQC component peaks are nonconcurrent magnitudes. No reinforcement capacity, ULS combination or code acceptance is claimed. Gravity loads and prescribed seismic mass intentionally have different accounting conventions.','',
           '| Building | Representative perimeter column | Gravity N (kN) | CQC earthquake N (kN) | G+Q minus N (kN) | G+Q plus N (kN) | Largest individual wall-base My peak (kN m) |',
           '|---|---|---:|---:|---:|---:|---:|']
    summaries=[]
    for name in('Plan3','Eccentric_Core_Demonstrator','NIST_Conditional'):
        result=json.loads((HW/'outputs'/name/'results.json').read_text());c=result['config'];n=c['storeys']
        ident='C5'if name=='Plan3'else c['columns'][0]['id']
        gravity=next(row for row in result['gravity']['member_forces']if row['group']=='column'and row['id']==ident and row['storey']==1)
        demand=next(row for row in result['spectrum']['CQC']['member_bottom_forces']if row['group']=='column'and row['id']==ident and row['storey']==1)
        NG=gravity['global_end_forces12'][2];NE=demand['bottom_global_Fx_Fy_Fz_Mx_My_Mz'][2]
        walls=[row for row in result['spectrum']['CQC']['member_bottom_forces']if row['group']=='wall'and row['storey']==1]
        wall=max(walls,key=lambda row:row['bottom_global_Fx_Fy_Fz_Mx_My_Mz'][4])
        MW=wall['bottom_global_Fx_Fy_Fz_Mx_My_Mz'][4]
        lines.append(f'| {name} | {ident} | {NG:.3f} | {NE:.3f} | {NG-NE:.3f} | {NG+NE:.3f} | {MW:.3f} ({wall["id"]}) |')
        P=np.arange(n,0,-1)*sum(c['gravity_loads_per_floor'].values())
        drift=np.max(np.abs(result['spectrum']['CQC']['corner_drift_ratio_x']),axis=1)*c['spectrum']['q']
        V=np.array(result['spectrum']['CQC']['storey_shear_x_kN'])
        theta=P*drift/V
        summaries.append({'building':name,'perimeter_column':ident,'gravity_N_kN':NG,'CQC_N_kN':NE,
            'unfactored_gravity_plus_minus_earthquake_N_kN':[NG-NE,NG+NE],
            'largest_individual_wall_base_My_peak_kN_m':MW,'wall_id':wall['id'],
            'stability_theta_screen_by_storey':theta.tolist(),
            'theta_scope':'Indicative P*q*max_corner_drift_ratio/V from separate CQC envelopes; not simultaneous code theta or a P-Delta analysis',
            'force_scope':'Per-component CQC magnitudes, not concurrent wall demand or capacity'})
    lines+=['','## Stability screen','',
            'For each storey the script forms P (known G+Q above), q times the maximum corner drift ratio, and the CQC storey shear. Their ratio is a sensitivity screen, not a simultaneous EN1998 stability coefficient: the ingredients are separate peak envelopes and the retained G+Q is not a certified seismic combination. A small value supports further first-order review but does not validate missing foundation, section or hazard data. A full geometric-stiffness rerun would settle the second-order contribution.','',
            '| Building | Maximum indicative theta |','|---|---:|']
    lines.extend(f'| {r["building"]} | {max(r["stability_theta_screen_by_storey"]):.6f} |'for r in summaries)
    lines+=['','C5 is the Plan3 upper-right perimeter column adjacent to the P5/P13 edge. The first listed perimeter column is used for each comparative rectangular plan. The full schedules remain in results.json. Compression is positive for the reported gravity base-end axial force. G+Q +/- earthquake is an explanatory unfactored envelope, not a prescribed design load combination.','']
    write(HW/'outputs/Step_07_Member_and_Stability_Readout.json',summaries)
    (HW/'Step_07_Member_Forces_and_Stability.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
    print('Read three building member-force and indicative stability summaries')


if __name__=='__main__':main()
