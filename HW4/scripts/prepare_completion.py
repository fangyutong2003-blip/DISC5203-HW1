"""Prepare the declared source comparator and new mass sensitivity before their solves."""
import copy
import json
from pathlib import Path
from prepare_inputs import default_config,regular_beams,write

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'


def main():
    original=json.loads((HW/'inputs/Plan3.json').read_text())
    revised=copy.deepcopy(original);ratio=9.81/8.75;revised['id']='Plan3_Mass_1t_R3'
    revised['mass_per_floor_t']=revised['mass_area_m2'];revised['mass_intensity_kN_m2']=9.81
    revised['polar_mass_t_m2']*=ratio;revised['legacy_exact_polar_mass_t_m2']*=ratio
    revised['status']='Agent-proposed prospective mass-definition sensitivity; original Plan3 baseline preserved'
    revised['assumptions'].append('Only inertial mass and inertia changed; gravity G+Q and stiffness are fixed for this controlled comparison')
    write(HW/'inputs/Plan3_Mass_1t_R3.json',revised)
    inch=.0254;B=240*inch;H=144*inch
    source=json.loads((HW/'sources/OpenSees_Public_Frame_Parameters.json').read_text())
    c=default_config('OpenSees_Public_Frame',3,B*B,[0.,0.],[-B/2,-B/2,B/2,B/2])
    c['height_m']=H;c['status']='Fully specified public OpenSees RC frame geometry/effective sections, course-normalised elastic adaptation'
    c['direct_spectrum_modes']=3
    c['source_url']=source['source_url'];c['source_parameter_record']='HW4/sources/OpenSees_Public_Frame_Parameters.json'
    c['columns']=[{'id':f'C{i+1}','centre_m':xy,'size_m':[24*inch,24*inch],
        'section_properties':{'A_m2':576*inch**2,'Iy_m4':28000*inch**4,'Iz_m4':28000*inch**4,'J_m4':5000*inch**4}}
        for i,xy in enumerate([[-B/2,-B/2],[B/2,-B/2],[B/2,B/2],[-B/2,B/2]])]
    c['beams']=regular_beams([-B/2,B/2],[-B/2,B/2],15*inch,18*inch)
    for b in c['beams']:b['section_properties']={'J_m4':4000*inch**4}
    c['gravity_loads_per_floor']={p['id']:8.75*B*B/4 for p in c['columns']}
    c['assumptions']+=source['adaptations']+['Column plotted square side is equivalent area-based geometry; source effective I and J override rectangular recomputation',
        'Empty wall list is a source feature; wall share is0 and core-only compliance is not applicable',
        'Symmetric x/y eigenvectors may rotate between eigensolvers; compare repeated-frequency subspaces']
    write(HW/'inputs/OpenSees_Public_Frame.json',c)
    print('Prepared mass revision and public frame; no solve executed')


if __name__=='__main__':main()
