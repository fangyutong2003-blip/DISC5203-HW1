"""Reuse retained geometry; export explicit 3D connection decisions before solving."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[2]
HW=ROOT/'HW4'


def read(name): return json.loads((ROOT/name).read_text(encoding='utf-8'))


def write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')


def wall_points(w):
    a=np.deg2rad(w['angle_deg']);u=np.array([np.cos(a),np.sin(a)]);v=np.array([-u[1],u[0]])
    c=np.array(w['centre_m'])
    return [c.tolist()]+[(c+i*w['length_m']/2*u+j*w['thickness_m']/2*v).tolist()for i in(-1,1)for j in(-1,1)]


def reconcile(config,source_beams,tolerance=.45,split_tolerance=.35):
    anchors=[(c['id'],c['centre_m'])for c in config['columns']]
    anchors += [(w['id']+('_centroid'if j==0 else '_corner'+str(j)),p)for w in config['walls']for j,p in enumerate(wall_points(w))]
    audit=[];mapped={}
    endpoints={tuple(b[k])for b in source_beams for k in('start_m','end_m')}
    for point in sorted(endpoints):
        distances=[float(np.linalg.norm(np.array(point)-p))for _,p in anchors];i=int(np.argmin(distances));name,target=anchors[i]
        adopt=distances[i]<=tolerance
        mapped[point]=target if adopt else list(point)
        audit.append({'source_xy_m':list(point),'nearest_support':name,'distance_m':distances[i],
                      'adopted_xy_m':mapped[point], 'decision':'connect to inherited support point'if adopt else 'retain shared beam joint; no new vertical support'})
    beams=[];splits=[]
    for source in source_beams:
        a=np.array(mapped[tuple(source['start_m'])]);b=np.array(mapped[tuple(source['end_m'])]);d=b-a;L2=d@d
        if L2<.01:raise ValueError('Collapsed beam '+source['id'])
        points=[(0.,a),(1.,b)]
        for col in config['columns']:
            c=np.array(col['centre_m']);t=float((c-a)@d/L2);distance=float(np.linalg.norm(c-a-t*d))
            if .025<t<.975 and distance<=split_tolerance and min(np.linalg.norm(c-a),np.linalg.norm(c-b))>.45:
                points.append((t,c));splits.append({'beam':source['id'],'column':col['id'],'distance_from_source_axis_m':distance})
        points.sort(key=lambda p:p[0])
        for j,((_,p),(_,q))in enumerate(zip(points,points[1:]),1):
            entry=copy.deepcopy(source);entry.update(start_m=p.tolist(),end_m=q.tolist(),parent_id=source['id'])
            if len(points)>2:entry['id']=source['id']+'_part'+str(j)
            beams.append(entry)
    config['beams']=beams
    config['connection_audit']={'matching_tolerance_m':tolerance,'column_split_tolerance_m':split_tolerance,
                                'endpoints':audit,'interior_column_splits':splits,
                                'interpretation':'Audited centreline reconciliation of inherited beam and image-derived support coordinates; not a new CAD survey or a physical rigid offset.'}


def default_config(name,n,area,cm,bounds):
    M=area*8.75/9.81;bx=bounds[2]-bounds[0];by=bounds[3]-bounds[1]
    return {'id':name,'storeys':n,'height_m':3.,'E_kN_m2':30e6,'nu':.2,'cracked_factor':.5,
            'mass_per_floor_t':M,'polar_mass_t_m2':M*(bx*bx+by*by)/12,'mass_intensity_kN_m2':8.75,
            'mass_area_m2':area,'CM_m':cm,'bounds_m':bounds,'Bx_m':bx,'By_m':by,
            'arm_stiffness_factor':100.,'columns':[],'walls':[],'beams':[],
            'spectrum':{'name':'Assumed EC8-shaped type-1 B design demand, not verified HK hazard',
                        'ag_g':.07,'soil_S':1.2,'TB_s':.15,'TC_s':.5,'TD_s':2.,'q':3.,'beta':.2,'damping_ratio':.05,'lambda':1.,'g_m_s2':9.81,
                        'status':'Assumed pending student/course L10 Appendix A review'},
            'gravity_convention':'Known G+Q nodal floor loads for accounting; no P-Delta in the elastic lateral model',
            'assumptions':['No member mass in addition to prescribed floor mass','Fixed base; no foundation flexibility',
                'Elastic material with reduced design-demand spectrum; q does not establish ductility',
                'No physical rigid offsets; artificial wall arms tested separately','No slab shell or nonlinear capacity'],
            'units':{'force':'kN','length':'m','time':'s','mass':'t','rotation':'rad'}}


def regular_beams(xs,ys,width=.35,depth=.65):
    beams=[]
    for y in ys:
        for a,b in zip(xs,xs[1:]):beams.append({'id':f'B{len(beams)+1:03d}','start_m':[a,y],'end_m':[b,y],'width_m':width,'depth_m':depth})
    for x in xs:
        for a,b in zip(ys,ys[1:]):beams.append({'id':f'B{len(beams)+1:03d}','start_m':[x,a],'end_m':[x,b],'width_m':width,'depth_m':depth})
    return beams


def main():
    legacy=read('HW3/outputs/Plan3/task3/Analytical_Result.json')
    geom=read('HW3/outputs/Plan3/task1/Elements_After_Reader_A.json')
    c=default_config('Plan3',5,legacy['mass']['equivalent_mass_area_m2'],legacy['mass']['CM_m'],[0.,-1.2,10.2,19.7])
    c['mass_per_floor_t']=legacy['mass']['one_storey_mass_t']
    c['legacy_exact_polar_mass_t_m2']=legacy['mass']['polar_mass_moment_about_CM_t_m2']
    c['legacy_HW3_CR_m']=legacy['cases'][legacy['adopted_case']]['CR_m']
    c['legacy_HW3_K_about_CM']=legacy['cases'][legacy['adopted_case']]['K_about_CM']
    floor=read('HW3/outputs/Plan3/task1/Floor_Dimension_Record.json')
    shape=unary_union([box(x,y,x+w,y+h)for x,y,w,h in floor['rectangles_m']])
    c['outline_corners_m']=[list(p)for p in shape.exterior.coords[:-1]]
    c['status']='Inherited provisional image-derived geometry, original unmodified walls; new continuous full-frame HW4 model'
    for e in geom['elements']:
        if e['class']=='column': c['columns'].append({'id':e['labels'][0],'centre_m':e['centre_m'],'size_m':[s/1000 for s in e['size_mm']]})
        else:c['walls'].append({'id':e['labels'][0],'centre_m':e['centre_m'],'length_m':max(e['size_mm'])/1000,
                                'thickness_m':min(e['size_mm'])/1000,'angle_deg':e['angle_deg']})
    sources=[]
    for row in csv.DictReader((ROOT/'Step_04_Beam_Census.csv').open(encoding='utf-8-sig')):
        sources.append({'id':row['beam_id'],'start_m':[float(row[k])for k in('x1_m','y1_m')],
                        'end_m':[float(row[k])for k in('x2_m','y2_m')],
                        'width_m':float(row['width_mm'])/1000,'depth_m':float(row['depth_mm'])/1000})
    reconcile(c,sources)
    c['gravity_loads_per_floor']={r['element_id']:float(r['total_G_per_floor_kN'])+float(r['total_Q_per_floor_kN'])
        for r in csv.DictReader((ROOT/'Step_02_Element_Load_Summary.csv').open(encoding='utf-8-sig'))}
    c['assumptions']+=['HW1 known G+Q includes slab/stair and vertical-member weights; old beam weights excluded in this gravity cross-check',
                         'S1 is a separately retained horizontal mass zone; O1/O2 remain empty',
                         'Bounding-box polar inertia is the assignment approximation; exact HW3 inertia retained for sensitivity']
    write(HW/'inputs/Plan3.json',c)

    d=default_config('Eccentric_Core_Demonstrator',8,24.*18.,[12.,9.],[0.,0.,24.,18.])
    d['status']='Fully specified original analytical demonstrator, not an observed public building'
    for x in(0.,6.,12.,18.,24.):
        for y in(0.,6.,12.,18.):
            if x==6 and y in(6,12):continue
            d['columns'].append({'id':f'C{len(d["columns"])+1:02d}','centre_m':[x,y],'size_m':[.6,.6]})
    d['walls']=[{'id':'W'+str(i+1),'centre_m':p,'length_m':6.,'thickness_m':.3,'angle_deg':a}
                for i,(p,a)in enumerate([([3.,9.],90),([9.,9.],90),([6.,6.],0),([6.,12.],0)])]
    reconcile(d,regular_beams([0.,6.,12.,18.,24.],[0.,6.,12.,18.]),tolerance=.35,split_tolerance=.1)
    # Add explicit beam junctions at wall centroids so all core faces join the frame.
    for w in d['walls']:
        p=np.array(w['centre_m'])
        # A real transfer beam joins the face centroid to the nearest grid joint.
        grid=min(([x,y]for x in(0.,6.,12.,18.,24.)for y in(0.,6.,12.,18.)),key=lambda q:np.linalg.norm(np.array(q)-p))
        if np.linalg.norm(np.array(grid)-p)>.05:
            d['beams'].append({'id':'CoreTie_'+w['id'],'start_m':p.tolist(),'end_m':list(grid),'width_m':.35,'depth_m':.65})
    d['assumptions']+=['Four separate rectangular wall members approximate an eccentric core; no closed-box warping or shear-flow certification',
                          'All dimensions and 8 storeys are analyst-defined; frame sections 600mm square, beams350x650mm']
    d['gravity_loads_per_floor']={v['id']:8.75*432/len(d['columns'])for v in d['columns']}
    write(HW/'inputs/Eccentric_Core_Demonstrator.json',d)

    ng=read('HW3/outputs/NIST/geometry_recovery_r1/Elements_Conditional.json')
    hand=read('HW3/outputs/NIST/engineering_r1_refined/Hand_Analysis.json')
    n=default_config('NIST_Conditional',5,hand['mass']['area_m2'],hand['mass']['CM_m'],[0.,0.,36.576,36.576])
    n['status']='Source-backed NIST Figure 2 five-storey comparative idealisation; not a reproduction of the source building structural design'
    n['source_url']='https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2351.pdf'
    n['source_figure']='Figure 2, printed page9, PDFpage17; retained HW3 source and measured coordinates'
    for e in ng['elements']:
        label=e.get('label')or e.get('labels',[None])[0]or e.get('id')
        if e['class']=='column':n['columns'].append({'id':label,'centre_m':e['centre_m'],'size_m':[.6,.6],
                                                    'section_provenance':'600mm square assumed for HW4; unknown in retained source crop'})
        else:n['walls'].append({'id':label,'centre_m':e['centre_m'],'length_m':max(e['size_mm'])/1000,
                               'thickness_m':min(e['size_mm'])/1000,'angle_deg':e['angle_deg']})
    axes=[0.,9.144,18.288,27.432,36.576]
    reconcile(n,regular_beams(axes,axes),tolerance=.6,split_tolerance=.1)
    n['gravity_loads_per_floor']={v['id']:8.75*n['mass_area_m2']/len(n['columns'])for v in n['columns']}
    n['assumptions']+=['21 visible column points retained; source text25 discrepancy unresolved',
        'Column600x600mm and beam350x650mm sections are new assumptions, not source-observed; section sensitivity required',
        'Five identical3m storeys are a course comparative idealisation, not asserted source building heights',
        'Wall lengths remain image-derived; thickness250mm remains inherited assumption',
        'Gravity slab G+Q divided among visible columns is accounting only, not a validated gravity design']
    write(HW/'inputs/NIST_Conditional.json',n)
    names=['HW4/sources/HW4_Assignment.md','HW4/sources/HW4_Assignment.pdf','HW3/params_mechanics.json',
           'HW3/outputs/Plan3/task1/Elements_After_Reader_A.json','HW3/outputs/Plan3/task1/Floor_Dimension_Record.json',
           'HW3/outputs/Plan3/task3/Analytical_Result.json','Step_04_Beam_Census.csv','Step_02_Element_Load_Summary.csv',
           'HW3/outputs/NIST/geometry_recovery_r1/Elements_Conditional.json','HW3/sources/third_plan_candidates/NIST_Source_Manifest.json']
    write(HW/'records/Step_01_Inherited_Source_Hashes.json',{'scope':'Original input bytes retained; code does not modify HW1-HW3',
        'files':[{'file':name,'sha256':hashlib.sha256((ROOT/name).read_bytes()).hexdigest()}for name in names]})
    for config in(c,d,n):
        print(config['id'],len(config['columns']),'columns',len(config['walls']),'walls',len(config['beams']),'beams/floor',
              'mass/floor',config['mass_per_floor_t'],'J',config['polar_mass_t_m2'])


if __name__=='__main__':main()
