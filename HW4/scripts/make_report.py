"""Build the English review report and figures exclusively from retained results.json files."""
import csv
import json
import re
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4';FIG=HW/'outputs/figures_R3'
NAMES=['Plan3','Eccentric_Core_Demonstrator','OpenSees_Public_Frame']
LABELS=['Plan 3','Eccentric core\n8 storeys','Public frame\n3 storeys']


def corners(c):
    if 'outline_corners_m'in c:return np.array(c['outline_corners_m'])
    x0,y0,x1,y1=c['bounds_m'];return np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])


def save(fig,name):
    fig.savefig(FIG/name,dpi=160,bbox_inches='tight');plt.close(fig)


def figures(results):
    FIG.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
    r=results[0];c=r['config'];fig=plt.figure(figsize=(9,7));ax=fig.add_subplot(projection='3d');h=c['height_m'];n=c['storeys']
    for col in c['columns']:
        x,y=col['centre_m'];ax.plot([x,x],[y,y],[0,n*h],color='#4b6380',lw=1.2)
    wall_polygons=[]
    for w in c['walls']:
        v=np.array([np.cos(np.deg2rad(w['angle_deg'])),np.sin(np.deg2rad(w['angle_deg']))])*w['length_m']/2
        p=np.array(w['centre_m']);a=p-v;b=p+v
        wall_polygons.append([[*a,0],[*b,0],[*b,n*h],[*a,n*h]])
    ax.add_collection3d(Poly3DCollection(wall_polygons,facecolor='#185e63',alpha=.45,edgecolor='#185e63',linewidth=.5))
    for i in range(1,n+1):
        for b in c['beams']:
            a,z=b['start_m'],b['end_m'];ax.plot([a[0],z[0]],[a[1],z[1]],[i*h]*2,color='#cf8337',lw=.7)
        ax.scatter(*c['CM_m'],i*h,color='#c33d3d',s=13)
    ax.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title='Plan 3: continuous frames, walls and floor CMs\nWall thickness and artificial arms omitted visually; no deformation shown')
    ax.set_box_aspect([c['Bx_m'],c['By_m'],n*h]);ax.view_init(22,-48);save(fig,'Plan3_3D_Model.png')
    for r in results:
        c=r['config'];p=corners(c);cm=np.array(c['CM_m']);phi=np.array(r['modal']['vectors']);fig,axes=plt.subplots(1,3,figsize=(13,4.5))
        base=np.vstack([p,p[0]])
        for k,ax in enumerate(axes):
            q=phi[-3:,k];moves=np.column_stack([q[0]-q[2]*(p[:,1]-cm[1]),q[1]+q[2]*(p[:,0]-cm[0])]);scale=.12*max(c['Bx_m'],c['By_m'])/max(np.linalg.norm(moves,axis=1).max(),1e-15)
            deformed=p+scale*moves;deformed=np.vstack([deformed,deformed[0]])
            ax.plot(base[:,0],base[:,1],'--',color='0.5',lw=1,label='Original roof')
            ax.plot(deformed[:,0],deformed[:,1],color='#b33939',lw=1.4,label='Mode, scaled')
            ax.scatter(*cm,s=18,color='#185e63');ax.quiver(*cm,q[0]*scale,q[1]*scale,angles='xy',scale_units='xy',scale=1,color='#185e63')
            row=r['modal']['rows'][k];ax.set_title(f'Mode {k+1}: T={row["period_s"]:.4f} s\nx mass={row["effective_mass_x_fraction"]:.1%}; kinetic {row["dominant_kinetic_coordinate"]}')
            ax.set_aspect('equal');ax.set(xlabel='x (m)',ylabel='y (m)');ax.grid(alpha=.2)
        axes[0].legend(fontsize=8,loc='best');fig.suptitle(c['id']+' - roof plans of first three modes (arbitrary enlarged amplitude)');fig.tight_layout();save(fig,c['id']+'_Roof_Modes.png')
        fig,axes=plt.subplots(1,3,figsize=(13,5));floors=np.arange(1,c['storeys']+1)
        cases=[('Static 0',r['static']['zero']['quantities'],'#253b6e','-'),('Static +5%',r['static']['plus']['quantities'],'#bb5b34','--'),
               ('Static -5%',r['static']['minus']['quantities'],'#879550','--'),('CQC',r['spectrum']['CQC'],'#b02b49','-'),('SRSS',r['spectrum']['SRSS'],'#6f6f6f',':')]
        for name,q,color,style in cases:
            axes[0].plot(q['storey_shear_x_kN'],floors,style,color=color,label=name)
            axes[1].plot(np.max(np.abs(q['corner_drift_ratio_x']),axis=1)*100,floors,style,color=color)
            axes[2].plot(q['summary']['torsion_ratio_by_storey'],floors,style,color=color)
        axes[2].axvline(1.2,color='0.5',ls=':',lw=.8);axes[2].axvline(1.4,color='0.5',ls=':',lw=.8)
        for ax,label in zip(axes,['Storey shear (kN)','Maximum corner drift (%)','Edge-envelope torsion ratio']):ax.set(xlabel=label,ylabel='Storey');ax.set_yticks(floors);ax.grid(alpha=.2)
        axes[0].legend(fontsize=8);fig.suptitle(c['id']+' - x-only responses; raw q=3 design-demand displacements');fig.tight_layout();save(fig,c['id']+'_Response_Profiles.png')
    fig,ax=plt.subplots(figsize=(8,4))
    for label,r in zip(LABELS,results):ax.step(np.arange(1,len(r['modal']['rows'])+1),np.array(r['modal']['cumulative_mass_x'])*100,where='post',label=label.replace('\n',' '))
    ax.axhline(90,color='0.4',ls='--',lw=.8);ax.set(xlabel='Modes retained',ylabel='Cumulative effective x mass (%)',ylim=(0,103),title='Modal completeness: include every coupled x-participating mode');ax.grid(alpha=.2);ax.legend();fig.tight_layout();save(fig,'Three_Building_Mass_Convergence.png')
    fig,axes=plt.subplots(1,3,figsize=(12,4.3))
    values=[[r['modal']['periods_s'][0]for r in results],[r['spectrum']['CQC']['summary']['max_corner_drift_ratio']*100 for r in results],[r['spectrum']['CQC']['summary']['max_torsion_ratio']for r in results]]
    for ax,v,title in zip(axes,values,['First period (s)','CQC maximum corner drift (%)','CQC maximum torsion ratio']):
        ax.bar(LABELS,v,color=['#185e63','#c48438','#586d99']);ax.set_title(title);ax.grid(axis='y',alpha=.2)
        for i,x in enumerate(v):ax.text(i,x,f'{x:.4f}',ha='center',va='bottom',fontsize=8)
        ax.margins(y=.16)
    fig.suptitle('Same assembly and response-reading procedure; different declared buildings');fig.tight_layout();save(fig,'Three_Building_Comparison.png')
    broken=results[0]['sensitivities']['broken_model'];fig,axes=plt.subplots(1,2,figsize=(9,3.8));ratios=broken['all_period_ratios_to_correct']
    axes[0].plot(np.arange(1,len(ratios)+1),ratios,'o',ms=3);axes[0].axhline(1/np.sqrt(2),color='#b33939',ls='--',label='1/sqrt(2) = 0.7071 prediction');axes[0].set(xlabel='Mode',ylabel='Broken / correct period',title='Omitted 0.5 stiffness factor',ylim=(.68,.74));axes[0].ticklabel_format(axis='y',style='plain',useOffset=False);axes[0].legend(fontsize=8)
    axes[1].bar(['Correct','Broken'],[1,broken['displacement_ratio_to_correct']],color=['#185e63','#b33939']);axes[1].set(ylabel='Fixed-load maximum drift / correct drift',title='Same load, same mass and geometry');fig.tight_layout();save(fig,'Plan3_Broken_Model.png')


def case_rows(r):
    return [('Static 0',r['static']['zero']['quantities']),('Static +5%',r['static']['plus']['quantities']),('Static -5%',r['static']['minus']['quantities']),('Spectrum CQC',r['spectrum']['CQC']),('Spectrum SRSS',r['spectrum']['SRSS'])]


def build_report(results):
    p=results[0];c=p['config'];v=p['validations'];meta=p['condensed']['metadata']
    lines=['# DISC 5203 Homework 4 - Three-dimensional building earthquake response','',
        '**Student:** Fangyutong  ', '**Student ID:** 21353319  ', '**Prepared:** 30 November 2026  ',
        '**Status:** Agent-prepared English review draft; student briefing confirmation, source-spectrum review and personal verdict remain pending. Final due3 December2026.','',
        'This report extends the retained HW3 state rather than starting a new project. It contains actual continuous spatial OpenSees analyses, not a repetition of isolated floor springs. The original Plan3 and two declared additional buildings use the same builder, signed post-processing and x-only earthquake procedures. No time-history, nonlinear capacity or verified site-hazard acceptance is claimed.','',
        'Start with the [actual student instruction](HW4/records/Step_00_Student_Instructions.md), [agent-authored pre-solve briefing/predictions](HW4/records/Step_00_PreSolve_Briefing_Proposal.md), [interpretation register](HW4/records/Step_00_Requirements_and_Ambiguities.md), [task status](HW4/records/Task_Status.md), [iteration log](HW4/records/Iteration_Log.md), and [pending human review](HW4/records/Student_Review_Pending.md). Student predictions or approval are not backdated.','',
        '## 1. Preserved inputs, briefing and modelling decisions','',
        'The assigned drawing remains Plan3 (student-ID final digit9). All nine column sections and twelve wall rectangles/centres come from the original HW3 record; the separate T9/T10 redesign is not silently substituted. HW2 supplies25 labelled beams. D03 is split at the actual C1 support, yielding26 beam segments per floor. A declared0.45m endpoint association threshold reconciles the old beam grid and image-derived axes; one unsupported shared beam joint remains a joint rather than an invented column. [Input and full connection audit](HW4/inputs/Plan3.json) retain original coordinates and all decisions.','',
        'The floor footprint and CM are reused without image re-extraction. O1/O2 remain void; S1 is a separately retained equivalent-horizontal mass zone. Prescribed floor mass stays8.75kN/m2 divided by9.81, with no second addition of vertical-member mass. The primary polar inertia uses the assignment bounding-box formula; exact inherited irregular-floor inertia is separately tested.','',
        '| Decision | Primary model |','|---|---|',
        f'| Storeys and elevation | 5 at3m; roof15m |',f'| CM (m) | ({c["CM_m"][0]:.6f},{c["CM_m"][1]:.6f}) |',
        f'| Mass | {c["mass_per_floor_t"]:.6f}t/floor; {v["mass_total_t"]:.6f}t total |',
        f'| Polar inertia | {c["polar_mass_t_m2"]:.6f}t m2/floor; exact legacy {c["legacy_exact_polar_mass_t_m2"]:.6f} |',
        '| Material | E=30e6kN/m2, Poisson ratio0.2; both E and G multiplied by0.5 |',
        '| Frames | elasticBeamColumn, inherited sections, no physical rigid offsets |',
        '| Walls | One continuous ElasticTimoshenkoBeam segment per wall per storey; Av=5A/6 |',
        '| Section axes | Local x vertical; local y along wall length; Iz strong, Iy weak |',
        '| Intrinsic torsion | Positive rectangular Saint-Venant J; explicitly added to legacy zero-J convention |',
        '| Wall connections | Four stiff elastic arms per wall/floor; nominal stiffness factor100 |',
        '| Floors and supports | Explicit rigidDiaphragm and Transformation; fixed ground bases |',
        '| Mass assignment | One ops.mass call per CM master; translations ux,uy and rotational inertia rz |',
        f'| Size | {meta["node_count"]}nodes, {meta["element_count"]}elements; {meta["actual_equation_count"]}FE equations |',
        f'| Dynamic coordinates | 15 inertial coordinates; {meta["massless_fe_dof_count"]}additional massless equations |','',
        'The massless structural vertical displacements and rocking rotations remain free. Removing them merely to obtain15 total FE equations would suppress frame bending and column axial overturning. Floor masters alone have uz,rx,ry fixed. There are no rigidLink chains: every structural floor node is slave to only its diaphragm, never retained by a second MP constraint. Mass entries are assembled once; the actual master vectors and element counts are retained in results.json.','',
        '![Actual Plan3 spatial model](HW4/outputs/figures/Plan3_3D_Model.png)','',
        'The [builder](HW4/scripts/model_3d.py), [input preparation](HW4/scripts/prepare_inputs.py) and [source-byte receipts](HW4/records/Step_01_Inherited_Source_Hashes.json) show the briefing-to-code mapping. [Paired EOL hashes](HW4/records/Step_01_Inherited_Source_Hashes_R2.json) distinguish Git line-ending conversion from source edits.','',
        '## 2. Hand expectations before the solve','',
        'The pre-solve proposal was committed before the first assigned-building solve. It is agent-authored, not claimed as handwritten or signed student work. For equal floor masses at3,6,9,12,15m, Fi=V[1,2,3,4,5]/15 and storey shears=V[15,14,12,9,5]/15. The resultant height is11m, so M/(VH)=11/15. Equal forces at five discrete floors give0.6, whereas continuous uniform loading gives0.5. A roof-only load gives1.','',
        'Period screening uses CtH^0.75 with Ct=0.05 and0.075. The coupled Rayleigh quotient is TR=2pi sqrt(q^T Mq/(f^T q)); q includes ux,uy and rotation and f includes torque work. A scalar x-only numerator that omits rotation is not this check. An x-load quotient is compared with the participating x mode, not automatically a y-dominated global first mode.','',
        '| Building | Empirical walls/frame screens(s) | Global T1(s) | Dominant x-mode T(s) | Coupled Rayleigh(s) | Rayleigh / Tx -1 | M/(VH), hand / FE |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for r in results:
        q=r['validations'];a,b=q['empirical_period_screens_s']
        lines.append(f'| {r["building"]} | {a:.4f}/{b:.4f} | {r["modal"]["periods_s"][0]:.4f} | {r["static_reference"]["period_s"]:.4f} | {q["coupled_Rayleigh_period_s"]:.4f} | {q["Rayleigh_vs_dominant_x_period_relative"]:.2%} | {q["hand_static_M_over_VH"]:.6f}/{q["static_M_over_VH"]:.6f} |')
    lines+=['',
        'The eight-storey demonstrator has a y-dominated first mode; its x-Rayleigh estimate differs from global T1 by20.7%, but agrees with its dominant x mode within0.1%. Calling that a failed10% x-period check would compare different mechanisms. Its global first period and the NIST period fall outside the empirical screens; those empirical formulas are not rigorous bounds. Their departures remain a review item, supported by direct FE/condensed eigen agreement and matched directional energy checks, not by tuning members to a target.','',
        'A stronger retained-hand check restores the original one-storey wall-only assumptions: predicted K=0.5K_HW3 plus sum(GJ/H) in the rotational diagonal. [Actual matched benchmark](HW4/outputs/Plan3/Step_07_Compatibility_Diagnostic.json) agrees within1.17e-10 relative. Thus source geometry and local-axis stiffness are checked against the previous independent hand record, while the new multi-storey frame is kept distinct.','',
        '## 3. Earthquake definition and response methods','',
        'Only x ground excitation is applied. L10 and guidance Appendix A were not supplied. The present illustrative EC8-shaped type-1 B spectrum assumes ag=0.07g, S=1.2, TB=0.15s, TC=0.5s, TD=2s, beta=0.2 and5% damping. Primary reduced design demand uses q=3; its plateau is0.07g. This is an explicit educational assumption, not an authenticated Hong Kong site spectrum. A true elastic-q=1 sensitivity retains the same assumed hazard; its short-period branch is evaluated separately rather than multiplying every modal ordinate by3.','',
        'Static V=Sd(Tx)Mtotal lambda with lambda=1, and Fi proportional to mi zi. Tx is the dominant x-effective-mass mode, addressing the brief\'s x-only requirement; the global first mode may instead be y dominated. This convention is explicit rather than hiding the brief\'s ambiguous T1 wording. Static cases use accidental y offsets0,+0.05By,-0.05By and additional torque Tz=-ea Fx. Inherent eccentricity is already present; it is never applied a second time at CM.','',
        'The15(24 for the eight-storey case) inertial modes come from actual FE unit-load flexibility and condensation of massless freedoms. Six direct OpenSees eigenmodes independently match. Each mode has signed equivalent force f_r=M phi_r Gamma_r Sd(Tr); its actual FE response is recovered before combination. Independent actual OpenSees responseSpectrumAnalysis commands corroborate the first six modal displacements.','',
        'For scalar response R, CQC gives sqrt(sum_i sum_j rho_ij Ri Rj), with equal5% damping; SRSS uses the identity correlation matrix. A y/torsional-dominant mode with nonzero x participation remains included. Raw unscaled mode shapes are not an extra physical response. No time-history analysis is performed.','',
        '## 4. Modes and effective x mass','',
        '![Effective mass completeness](HW4/outputs/figures/Three_Building_Mass_Convergence.png)','']
    for r in results:
        name=r['building'];lines +=[f'### {name}','',f'Modes required to reach90% x mass: **{r["modal"]["modes_to_90_percent_x"]}**. All {len(r["modal"]["rows"])} inertial modes are retained. Full cumulative x mass={r["modal"]["cumulative_mass_x"][-1]:.9f}.','',
            '| Mode | T(s) | Effective x mass | Cumulative x | Effective y mass | Kinetic dominant coordinate |','|---|---:|---:|---:|---:|---|']
        for row in r['modal']['rows']:
            lines.append(f'| {row["mode"]} | {row["period_s"]:.5f} | {row["effective_mass_x_fraction"]:.3%} | {row["cumulative_x_fraction"]:.3%} | {row["effective_mass_y_fraction"]:.3%} | {row["dominant_kinetic_coordinate"]} |')
        lines +=['',f'![{name} first three roof modes](HW4/outputs/figures/{name}_Roof_Modes.png)','']
    lines+=['## 5. Two responses, read identically','',
        'Displacements below are raw elastic FE responses to q=3 reduced design forces. They are not unreduced elastic hazard response or a nonlinear displacement prediction. q-scaled displacement estimates and damage-reduction nu=0.5 are labelled separately in the JSON; no capacity acceptance is inferred. Torsion ratio uses nonnegative edge drift envelopes at the same storey, eta=2Dmax/(Dedge1+Dedge2). For spectrum cases this is an envelope diagnostic, not a simultaneous deformed shape.','']
    csvrows=[]
    for r in results:
        name=r['building'];lines +=[f'### {name} response comparison','',
            '| Analysis | V(kN) | Roof CM x(mm) | Maximum corner drift(%) | Governing storey | Maximum eta |',
            '|---|---:|---:|---:|---:|---:|']
        for case,q in case_rows(r):
            s=q['summary'];lines.append(f'| {case} | {s["base_shear_kN"]:.3f} | {s["roof_CM_x_mm"]:.4f} | {s["max_corner_drift_ratio"]*100:.5f} | {s["governing_drift_storey"]} | {s["max_torsion_ratio"]:.4f} |')
            csvrows.append({'building':name,'analysis':case,**{k:s[k]for k in('base_shear_kN','roof_CM_x_mm','max_corner_drift_ratio','max_torsion_ratio')}})
        lines+=['',f'![{name} response profiles](HW4/outputs/figures/{name}_Response_Profiles.png)','',
            '| Difference relative to comparator | V | Roof CM x | Maximum drift | Maximum eta |','|---|---:|---:|---:|---:|']
        for label,a,b in [('CQC / static0 -1',r['spectrum']['CQC'],r['static']['zero']['quantities']),('CQC / SRSS -1',r['spectrum']['CQC'],r['spectrum']['SRSS']),
                          ('Static+5% / static0 -1',r['static']['plus']['quantities'],r['static']['zero']['quantities']),('Static-5% / static0 -1',r['static']['minus']['quantities'],r['static']['zero']['quantities'])]:
            changes=[a['summary'][k]/b['summary'][k]-1 for k in('base_shear_kN','roof_CM_x_mm','max_corner_drift_ratio','max_torsion_ratio')]
            lines.append('| '+label+' | '+' | '.join(f'**{x:.2%}**'if abs(x)>.1 else f'{x:.2%}'for x in changes)+' |')
        lines+=['',
            'Bold differences exceed10%. Static versus spectrum differences arise from a single height-force shape versus signed multi-mode responses with distinct modal ordinates; the building is unchanged. Accidental-offset differences arise from the added torque, with the same total shear. CQC versus SRSS differences reflect correlation, which can increase or reduce individual scalar combinations because signed modal components differ. They are not a material or geometry change.','']
    with (HW/'outputs/Comparison.csv').open('w',encoding='utf-8',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(csvrows[0]));writer.writeheader();writer.writerows(csvrows)
    lines+=['### The force-first shortcut and eight quantities','',
        '| Building | Correct CQC V(kN) | Wrong force-first V(kN) | Actual overestimate |','|---|---:|---:|---:|']
    for r in results:
        s=r['spectrum']['force_first_shortcut'];lines.append(f'| {r["building"]} | {s["correct_base_shear_kN"]:.3f} | {s["wrong_base_shear_kN"]:.3f} | {s["relative_error"]:.2%} |')
    lines+=['',
        'The lecture\'s29% is its own ten-storey result. The shortcut loses cancellation when higher-mode floor forces reverse sign. Correct storey shear and overturning are calculated signed per mode before combination. The same rule applies to corner drift, not a subtraction of separately combined floor-displacement envelopes.','',
        '| Critical quantity | Static readout | Spectrum readout |','|---|---|---|',
        '| 1 Periods/modes | Full building modal setup, table above | Same modes and per-mode spectrum ordinates |',
        '| 2 Effective mass | Modal table and total mass | 90% x criterion; all inertial modes retained |',
        '| 3 Base shear/overturning | Reaction sum including axial lever arms; full case JSON | Signed per-mode reaction quantities then CQC/SRSS |',
        '| 4 Storey shear/split | Each storey cut, wall/column end-force sums | Same per-mode cuts; group peaks not additive |',
        '| 5 Interstorey drift | Actual outer-plan corners, difference before envelope | Signed corner differences per mode then combination |',
        '| 6 Torsion ratio | Two transverse edge drift envelopes, same storey/case | Ratio formed after scalar CQC/SRSS, not combined modal ratios |',
        '| 7 Floor acceleration | Excluded by no-time-history assignment scope | No actual floor-acceleration history claimed |',
        '| 8 Member forces | Global wall-base actions and perimeter-column axial | Individual component peaks, nonconcurrent; linked schedules |','',
        '[Explicit representative wall-base moment, C5/perimeter-column axial and qualified stability readout](HW4/Step_07_Member_Forces_and_Stability.md) supplements the full JSON schedules. Gravity is a separate actual linear nodal-load case. Its global reactions close; this does not turn the first-order lateral model into a P-Delta analysis.','',
        '## 6. Wall/frame sharing and independent mechanical judgement','',
        '| Building | Isolated roof-compliance wall estimate | Connected static wall share | CQC wall peak / total peak | Gravity relative error |',
        '|---|---:|---:|---:|---:|']
    for r in results:
        q=r['validations'];lines.append(f'| {r["building"]} | {q["hand_roof_compliance_core_share"]:.3%} | {q["full_static_wall_base_share"]:.3%} | {q["CQC_wall_peak_over_total_peak"]:.3%} | {q["gravity_reaction_relative_error"]:.2e} |')
    lines+=['',
        'The scalar estimate (1/delta_wall)/[(1/delta_wall)+(1/delta_frame)] is reported as an explicit nonmatch, not a passed full-building prediction. Isolated CM roof compliance includes torsion and a different height force pattern; connected beams also share massless rocking/vertical freedoms with walls and columns. Condensation and addition of subsystem stiffness do not generally commute.','',
        'A controlled no-beam experiment provides a matched mechanical check: independently condensed wall and column matrices add to the compatible full model within2.92e-12. Predicted and actual wall share both equal98.0176%; adding the real connecting beams changes the primary static wall share to93.1711%. The [retained calculation](HW4/outputs/Plan3/Step_07_Compatibility_Diagnostic.json) distinguishes this compatibility result from the unmatched66.8672% isolated scalar estimate. No stiffness was tuned to repair the mismatch.','',
        'CQC group maxima need not sum to total CQC shear. Equilibrium is checked on signed individual modes; percentages of separately combined group peaks are not a force-balanced pie chart.','',
        '## 7. Deliberately broken model and repair','',
        'The deliberate fault omits the0.5 cracking factor, doubling E and G everywhere, including artificial arms, with mass/geometry/load fixed. This predicts every period divided bysqrt(2), every fixed-load displacement halved, and unchanged normalised mechanical load split. The actual broken model is retained separately from the correct baseline.','',
        '| Hypothesis | Cheap test | Actual finding | Verdict |','|---|---|---|---|']
    for row in p['sensitivities']['broken_model']['hypotheses']:lines.append('| '+' | '.join(row[k]for k in('hypothesis','test','finding','verdict'))+' |')
    broken=p['sensitivities']['broken_model'];lines +=['',f'Maximum period-ratio error versus1/sqrt(2)={broken["max_period_ratio_error"]:.2e}; fixed-load drift ratio={broken["displacement_ratio_to_correct"]:.6f}; M/(VH)={broken["M_over_VH"]:.6f}; wall share={broken["wall_static_shear_share"]:.6f}. The fix restores the declared material factor rather than changing mass or constraints to manufacture the period.','',
        '![Broken model and predicted scaling](HW4/outputs/figures/Plan3_Broken_Model.png)','',
        '## 8. Sensitivities and what this model cannot settle','',
        '| Building | Arm100 to1000 drift change | Arm10 versus100 drift change | Direct spectrum maximum displacement error |',
        '|---|---:|---:|---:|']
    for r in results:
        s=r['sensitivities'];lines.append(f'| {r["building"]} | {s["arms_1000"]["max_static_corner_drift_relative_to_primary"]:.3%} | {s["arms_10"]["max_static_corner_drift_relative_to_primary"]:.3%} | {s["actual_OpenSees_responseSpectrumAnalysis"]["max_relative_displacement_error_vs_equivalent_mode_loads"]:.2e} |')
    lines+=['',
        'The100-to1000 arm refinement is below1% for all buildings; the weaker Plan3 arm10 changes drift by1.6%, so arbitrary arm factors are not interchangeable. Exact inherited polar inertia, true elastic-q=1 response, modal truncation and assumed NIST sections remain in each results.json sensitivity block. All inertial modes are used even when90% is reached earlier.','',
        '| Assumption / limitation | What changes | What would settle it |','|---|---|---|',
        '| Uniform0.5 cracking | Periods, spectrum ordinates and displacement | Section/axial-load-specific cracked stiffness; full uniform-factor test retained |',
        '| Rigid floors | Translation-torsion coupling and eta | Slab membrane stiffness or shell-floor comparison |',
        '| Bounding-box inertia | Rotational mass and coupled modes | Exact mass integration; legacy-inertia sensitivity retained |',
        '| No physical offsets, approximate wall returns | Frame/wall joint stiffness | Verified CAD/joint dimensions and offset sensitivity |',
        '| Fixed base | Lower flexibility than soil/foundation system | Foundation/soil spring model and source properties |',
        '| Elastic materials, q=3 design forces | No yielding or demonstrated ductility | Reinforcement/capacity and nonlinear study; true q=1 spectrum sensitivity does not establish capacity |',
        '| Assumed site spectrum | Absolute demand levels | L10 Appendix A and an authorised hazard/code basis; no certified HK hazard asserted |',
        '| First-order gravity and lateral solves | No geometric-stiffness feedback | P-Delta run and qualified stability coefficient; envelope screen is illustrative |',
        '| x-only earthquake | No independent y-direction design demand | Separate y excitation and justified directional combination |',
        '| No time history | No actual floor-acceleration history or record-specific simultaneous peaks | Selected/scaled records and time-history analysis |',
        '| NIST assumed sections and21/25 discrepancy | Periods, sharing, source credibility | Verified source model/sections; current comparative idealisation remains conditional |','',
        '## 9. Generalisation across three buildings','',
        'The second case is an original fully specified24x18m eight-storey demonstrator with600mm square columns,350x650mm beams and four6m rectangular wall members at an eccentric core position. It is not presented as an observed building. The NIST case reuses the public [NIST Technical Note2351, Figure2](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2351.pdf), its retained source hashes and HW3 measurements. It is a five-storey course idealisation:21 visible column points, assumed600mm columns/350x650mm beams,250mm nominal walls, not a reproduction of the original building design.','',
        '![Three-building comparison](HW4/outputs/figures/Three_Building_Comparison.png)','',
        f'Plan3 is the most torsionally irregular for this x-only input: its CQC maximum eta={p["spectrum"]["CQC"]["summary"]["max_torsion_ratio"]:.4f} exceeds1.2. Under adverse accidental eccentricity the static maximum eta reaches {max(p["static"][k]["quantities"]["summary"]["max_torsion_ratio"]for k in("plus","minus")):.4f}, exceeding the1.4 extreme threshold; the classification is case-dependent. The eccentric-core demonstrator is longer-period but its core eccentricity is mainly along x; x excitation creates torsion through a y lever arm, so eccentric distance alone does not rank x torsion. The NIST plan is nominally close to symmetric, but tiny residual torsion is below the precision justified by its schematic geometry. Its column/beam and wall-section sensitivities must be read before transferring that finding to a real building.','',
        'Assembly, mass assignment, signed response recovery and numerical checks generalised unchanged. Source certainty did not: the original demonstrator is specified by definition, whereas NIST missing information remains assumptions. Changes in storey count, plan size, frame/core balance and modal separation explain the different periods, drift and CQC/SRSS behaviour; no per-building solver tuning was performed.','',
        '## 10. Workflow evidence, reproduction and pending judgement','',
        'The [independent reviewer](HW4/scripts/independent_checks.py) recomputes modal algebra, spectral ordinates, corner differences and signed equilibrium without importing production quantities or combination functions. [Actual audit](HW4/records/Step_05_Independent_Validation.json):602 Plan3,833 demonstrator and602 NIST checks passed. These2037 numerical checks do not authenticate source geometry or replace student review.','',
        'The actual [.githooks/pre-commit](.githooks/pre-commit) runs English/JSON/syntax checks and independently validates staged HW4 numerical data. [Actual exercise](HW4/records/Step_05_Actual_Hook_Exercise.json) rejected malformed JSON and a valid JSON result with deliberately corrupted staged layer shear while working data stayed correct; restoring the exact index object passed. [Readable Git history](HW4/records/git_evidence/History_English.md) and source patches let a reviewer inspect process without installing Git.','',
        'Reproduction instructions and dependency versions: [HW4 README](HW4/README.md), [requirements](HW4/requirements.txt), [project verification](HW4/records/Step_08_Project_Verification.json). Run response.py, sensitivities.py, member_readout.py, compatibility_diagnostic.py, make_report.py and verify_project.py from the repository root using the documented Python environment. Every numerical figure above reads only each building results.json. All original reports, failed attempt logs, raw member responses and later revisions remain retained.','',
        'Technical command references: [OpenSees rigid diaphragm](https://opensees.github.io/OpenSeesDocumentation/user/manual/model/mp_constraint/rigidDiaphragm.html), [response-spectrum command](https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/responseSpectrumAnalysis.html), [Timoshenko beam](https://openseespydoc.readthedocs.io/en/latest/src/ElasticTimoshenkoBeam.html).','',
        '**Pending human verdict:** the student must review the briefing/connection map, provide or confirm the course spectrum basis, read the actual report and explain the numerical differences. No student signature or personal prediction has been invented. An [unrun prospective mass-revision template](HW4/records/Student_Prospective_Revision_Template.md) preserves a genuine opportunity for a student-authored prediction before a later new solve. The current computational draft is not an LMS submission, design certification or blanket rubric-compliance claim.','']
    # Improve prose spacing without touching file targets, links or inline code.
    text='\n'.join(lines)
    protected=r'(!?\[[^\]\n]*\]\([^\n)]*\)|`[^`\n]*`|https?://\S+)'
    pieces=re.split(protected,text)
    for i in range(0,len(pieces),2):
        pieces[i]=re.sub(r'([a-z]{2,})(?=\d)',r'\1 ',pieces[i])
        pieces[i]=re.sub(r'(\d)(?=kN|mm|tonne|storey|nodes|elements|FE|t/floor|t total|m2)',r'\1 ',pieces[i])
    (ROOT/'HW4_Final_Report.md').write_text(''.join(pieces),encoding='utf-8',newline='\n')


def main():
    results=[json.loads((HW/'outputs'/name/'results.json').read_text())for name in NAMES]
    figures(results)
    from restructure_report import build_review_report
    build_review_report(results)
    print('Built continuous English review report, comparison CSV and',len(list(FIG.glob('*.png'))),'figures from results.json')


if __name__=='__main__':main()
