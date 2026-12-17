"""Curated artistic rules. Executable observations are not aesthetic approval."""
from dataclasses import dataclass
from enum import Enum
from typing import Final
from pgf.domain.guidance import Bound, Guidance, Metric, RuleId
from pgf.domain.model import Request, Role, Size, Technique

class Topic(str, Enum):
    DESIGN = 'design'
    GESTURE = 'gesture'
    ANATOMY = 'anatomy'
    FACE = 'face'
    HAIR = 'hair'
    GARMENT = 'garment'
    VALUE = 'value'
    COLOR = 'color'
    PIXEL = 'pixel'
    MOTION = 'motion'
    REVIEW = 'review'

class Source(str, Enum):
    CAPCOM = 'https://gvaat.com/blog/analyzing-capcoms-anatomy-guide-with-english-translation-part-1/'
    CAPCOM_2 = 'https://gvaat.com/blog/analyzing-capcoms-anatomy-guide-with-english-translation-part-2/'
    SQUARE = 'https://www.famitsu.com/news/201807/17160714.html'
    PIXPIL = 'https://www.gamedeveloper.com/art/eastward-s-creators-share-insights-on-making-pixel-art-adventures'
    SAINT = 'https://saint11.org/blog/pixel-art-tutorials/'
    SILHOUETTE = 'https://www.patreon.com/saint11/posts/character-design-7530899'
    JOINT = 'https://pixeljoint.com/forum/forum_posts.asp?TID=11299'
    GESTURE = 'https://www.proko.com/course-lesson/what-you-need-to-know-about-gesture'
    MANNEQUIN = 'https://www.proko.com/course-lesson/mannequinization-structure-of-the-human-body/'
    DRAPERY = 'https://www.proko.com/course-lesson/a-review-of-the-7-folds'
    COMPRESSION = 'https://www.proko.com/course-lesson/intro-to-compression-half-lock-folds'
    TENSION = 'https://www.proko.com/course-lesson/intro-to-pipe-folds-and-diaper-folds'
    FACE = 'https://www.slynyrd.com/blog/2020/7/28/pixelblog-29-anime-faces-and-hair'
    SPRITES = 'https://www.slynyrd.com/blog/2019/10/21/pixelblog-22-top-down-character-sprites'
    MOTION = 'https://www.slynyrd.com/blog/2025/3/24/pixelblog-55-top-down-character-animation'
    HUMAN = 'https://www.slynyrd.com/blog/2024/3/25/pixelblog-49-realistic-human-anatomy'
    HEAD = 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-3-axial-muscles-of-the-head-neck-and-back'
    SHOULDER = 'https://openstax.org/books/anatomy-and-physiology-2e/pages/8-1-the-pectoral-girdle'
    ARM = 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-5-muscles-of-the-pectoral-girdle-and-upper-limbs'
    LEG = 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-6-appendicular-muscles-of-the-pelvic-girdle-and-lower-limbs'
    VALVE = 'https://help.steampowered.com/en/faqs/view/0688-7692-4D5A-1935'
    GESTALT = 'https://pubmed.ncbi.nlm.nih.gov/22845751/'
    SHAPE = 'https://architecture.mit.edu/news/shape-computation-fifty-years-1972-2022'
    IK = 'https://www.andreasaristidou.com/FABRIK'
    PIXELATION = 'https://uwspace.uwaterloo.ca/items/479409aa-59f3-4554-ae74-9a756fa8eb41'
    ABSTRACTION = 'https://cragl.cs.gmu.edu/pixelate/journal.html'
    OKLAB = 'https://bottosson.github.io/posts/oklab/'
    CIE = 'https://www.cie.co.at/publications/colorimetry-part-4-cie-1976-lab-colour-space-1'
    AA = 'https://diglib.eg.org/items/d3a51944-0bfd-4af6-b5e2-e0923fdd14ee'
    SUBPIXEL = 'https://www.patreon.com/saint11/posts/1-pixel-movement-7652033'

@dataclass(frozen=True, slots=True)
class Principle:
    id: RuleId
    topic: Topic
    technique: Technique
    sources: tuple[Source, ...]
    procedure: str
    preserves: str
    evidence: str
    limitation: str
    metric: Metric | None = None
    bound: Bound = Bound.MINIMUM
    limit: float = 0.0
    scale_area: bool = False
    roles: tuple[Role, ...] = ()
    minimum_size: Size = Size.PX48

    def __post_init__(self) -> None:
        if type(self.id) is not RuleId or not isinstance(self.topic, Topic) or not isinstance(self.technique, Technique):
            raise TypeError('Invalid rule semantics')
        if type(self.sources) is not tuple or not self.sources or not all(isinstance(s, Source) for s in self.sources):
            raise ValueError('Source provenance required')
        if not all(type(s) is str and s.strip() for s in (self.procedure, self.preserves, self.evidence, self.limitation)):
            raise ValueError('Incomplete artistic procedure')
        if type(self.roles) is not tuple or not all(isinstance(r, Role) for r in self.roles) or not isinstance(self.minimum_size, Size):
            raise TypeError('Invalid applicability')
        if self.metric is not None:
            Guidance(self.id, self.metric, self.bound, self.limit)

    def applies(self, request: Request) -> bool:
        return request.size >= self.minimum_size and (not self.roles or request.design.role in self.roles)

    def guidance(self, request: Request) -> Guidance | None:
        if self.metric is None or not self.applies(request):
            return None
        limit = max(1., self.limit * (int(request.size)/96)**2) if self.scale_area else self.limit
        if self.metric is Metric.PALETTE_COUNT and request.size <= Size.PX64:
            limit = 32.
        return Guidance(self.id, self.metric, self.bound, limit)


def rule(identity: str, topic: Topic, technique: Technique, sources: tuple[Source, ...], procedure: str,
         preserves: str, evidence: str, limitation: str, metric: Metric | None = None,
         bound: Bound = Bound.MINIMUM, limit: float = 0.0, scale_area: bool = False,
         roles: tuple[Role, ...] = (), minimum_size: Size = Size.PX48) -> Principle:
    return Principle(RuleId(identity), topic, technique, sources, procedure, preserves, evidence, limitation,
                     metric, bound, limit, scale_area, roles, minimum_size)

# Rules are original PGF operational interpretations of public sources. Thresholds are
# experimental PGF policies, not numeric recommendations attributed to the sources.
T = Topic
K = Technique
S = Source
M = Metric
B = Bound
PRINCIPLES: Final[tuple[Principle, ...]] = (
    rule('design.narrative', T.DESIGN,K.INTENT,(S.SQUARE,), 'Translate character function into morphology, posture, materials and focal priorities before drawing.', 'Identity', 'Compare briefs against silhouettes and costume topology.', 'General narrative parsing not implemented.'),
    rule('design.silhouette', T.DESIGN,K.SILHOUETTE,(S.SILHOUETTE,S.VALVE), 'Compare filled silhouettes before internal detail; reject disconnected visible masses.', 'Contour and negative space', 'Count foreground pixels outside largest 4-connected component.', 'Detached props may require their own semantic policy.',M.DISCONNECTED_PIXELS,B.MAXIMUM,0),
    rule('design.shape_family',T.DESIGN,K.INTENT,(S.SHAPE,S.SAINT),'Choose dominant angular, curved or block motifs; repeat only in subordinate regions.','Role identity','Compare role-conditioned shape distributions.','No general shape grammar interpreter yet.'),
    rule('design.contrast_priority',T.DESIGN,K.PALETTE,(S.VALVE,S.GESTALT),'Allocate contrast according to focal region, not uniform detail across the body.','Legible hierarchy','Compare local focal and peripheral contrasts.','Existing focal diagnostic is a limited proxy.'),
    rule('design.negative_space',T.DESIGN,K.SILHOUETTE,(S.SILHOUETTE,S.GESTALT),'Reserve visible separation between leg masses where the pose calls for it.','Pose readability','Fraction of empty cells inside lower-body spans.','Open stance heuristic; not valid for every pose.',M.NEGATIVE_SPACE,B.MINIMUM,.025),
    rule('design.scale_abstraction',T.DESIGN,K.PROPORTION,(S.SPRITES,S.PIXELATION),'At lower native resolutions favor recognizable head and limb masses; remove interior details before reducing essential features.','Identity across native sizes','Compare independently constructed 48, 64, 96 and 128 pixel variants.','Stylization depends on art direction; no universal head ratio.'),
    rule('design.asymmetry',T.DESIGN,K.GESTURE,(S.GESTURE,S.SQUARE),'Use deliberately unequal shoulder and pelvic tilt, limb targets and accessories.','Anatomical attachment','Compare mirrored silhouette and gesture.','Do not force asymmetry for symmetrical poses.'),
    rule('gesture.action_line',T.GESTURE,K.GESTURE,(S.GESTURE,), 'Build a continuous head-to-support action curve before individual masses.','Gesture continuity','Inspect action line over silhouette.','General action-curve solver pending.'),
    rule('gesture.support',T.GESTURE,K.GESTURE,(S.GESTURE,S.LEG), 'Place contact anchors first; evaluate projected body centroid against support span.','Ground contact','Inspect contacts and centroid for each pose.','Centroid is not physical center of mass.'),
    rule('gesture.joint_chain',T.GESTURE,K.GESTURE,(S.IK,S.ARM), 'Constrain limb lengths and bend direction; reject unreachable targets rather than stretching.','Segment lengths','Check joint distance and target residual.','Current two-link IK is not full FABRIK.'),
    rule('gesture.rhythm',T.GESTURE,K.GESTURE,(S.GESTURE,S.HUMAN),'Alternate compression and extension through the contour on opposing sides.','Gesture and weight','Compare opposing contour curvature.','Rhythm remains a visual judgment.'),
    rule('anatomy.shoulder_girdle',T.ANATOMY,K.PROPORTION,(S.SHOULDER,S.CAPCOM),'Separate clavicle slope, scapular anchor and deltoid cap; join neck to rib cage.','Shoulder attachment','Landmark and overlap sheet.','No physiological scapular motion.'),
    rule('anatomy.torso',T.ANATOMY,K.BODY,(S.MANNEQUIN,S.CAPCOM),'Construct rib cage and pelvis separately, with a narrower waist and oblique connection.','Body topology','Compare silhouettes and torso centerlines.','Stylized planar masses, not anatomical simulation.'),
    rule('anatomy.forearm',T.ANATOMY,K.BODY,(S.CAPCOM,S.ARM),'Use elbow landmark, offset forearm belly and narrowed wrist; choose contour by hand orientation.','Joint continuity','Measure limb profile widths.','Independent pronation/supination not implemented.'),
    rule('anatomy.thigh_calf',T.ANATOMY,K.BODY,(S.CAPCOM_2,S.LEG),'Use distinct thigh, knee, calf and ankle width profiles rather than uniform cylinders.','Limb lengths','Inspect medial and lateral mass rhythm.','No individual muscle reconstruction.'),
    rule('anatomy.hand_presence',T.ANATOMY,K.BODY,(S.ARM,S.MANNEQUIN),'Reserve readable hand area and separate palm from forearm.','Wrist and grasp intent','Count visible hand-region pixels.', 'Area alone does not establish articulation.',M.HAND_PIXELS,B.MINIMUM,8,True),
    rule('anatomy.thumb_opposition',T.ANATOMY,K.BODY,(S.ARM,S.MANNEQUIN),'Place palm, thumb root and opposing digit masses in a wrist-aligned frame.','Grasp silhouette','Inspect palm-thumb negative space.','Individual digit kinematics pending.'),
    rule('anatomy.foot_presence',T.ANATOMY,K.BODY,(S.LEG,S.CAPCOM_2),'Reserve a distinct heel, instep and toe mass under each ankle.','Ground anchor','Count visible foot-region pixels.','Area does not guarantee correct foot anatomy.',M.FOOT_PIXELS,B.MINIMUM,16,True),
    rule('anatomy.foreshortening',T.ANATOMY,K.PROPORTION,(S.HUMAN,S.MANNEQUIN),'Author view-specific planar width and overlap rules rather than project a 3D mesh.','Identity across views','Compare front, side and rear landmark sheets.','Current route has only one view.'),
    rule('face.eye_budget',T.FACE,K.FACE,(S.FACE,S.PIXELATION),'Allocate native cells for the eyes before hair and decorative details.','Eye recognition','Count visible eye-region cells.','Count is only a visibility proxy.',M.EYE_PIXELS,B.MINIMUM,4,True),
    rule('face.mouth_budget',T.FACE,K.FACE,(S.FACE,S.HEAD),'Reserve mouth pixels for expression; protect the mouth silhouette against cleanup.','Expression','Count visible mouth-region cells.','No recognition or emotion classifier.',M.MOUTH_PIXELS,B.MINIMUM,2,True),
    rule('face.brow_budget',T.FACE,K.FACE,(S.HEAD,S.FACE),'Keep brow gesture separable from the hair fringe at larger native scales.','Expression','Count visible brow cells.','Browless or intentionally occluded designs require exception policy.',M.BROW_PIXELS,B.MINIMUM,2,True,minimum_size=Size.PX96),
    rule('face.planar_morphology',T.FACE,K.FACE,(S.CAPCOM_2,S.FACE),'Parameterize forehead, cheek, jaw and chin separately; use near/far facial feature widths.','Identity','Compare isolated head silhouettes.','General craniofacial parameter space pending.'),
    rule('face.coordinated_actions',T.FACE,K.FACE,(S.HEAD,S.FACE),'Coordinate eyelids, brows, cheeks and mouth when changing expression.','Stable facial identity','Compare aligned expression sets.','Not a complete physiological or FACS implementation.'),
    rule('hair.face_clearance',T.HAIR,K.FACE,(S.FACE,S.SAINT),'Layer rear hair, face, fringe and protected features; reserve exposed facial area.','Face visibility','Measure face share of visible cranial regions.','Intentional masked characters excluded from current design scope.',M.FACE_SHARE,B.MINIMUM,.30),
    rule('hair.directional_groups',T.HAIR,K.FACE,(S.FACE,S.SAINT),'Establish primary flow from roots, secondary clumps and tapered tips; concentrate highlights along flow.','Hair identity','Inspect directional lock groups.','No full vector-field solver yet.'),
    rule('hair.shape_hierarchy',T.HAIR,K.FACE,(S.FACE,S.GESTALT),'Allocate primary cap, secondary locks and minimal small accents rather than equal noisy marks.','Silhouette','Inspect hair in grayscale and silhouette.','Group sizes depend on style, not universal ratios.'),
    rule('garment.attachment',T.GARMENT,K.BODY,(S.DRAPERY,S.MANNEQUIN),'Attach garment panels to shoulder, waist, wrist and closure anchors.','Clothing-body relationship','Inspect panel continuity and anchor correspondence.','No cloth physics.'),
    rule('garment.pipe',T.GARMENT,K.BODY,(S.TENSION,),'Generate long tapered fold planes from a supported edge along the garment flow.','Panel boundaries','Inspect fold direction and decreasing width.','Fold operator pending.'),
    rule('garment.two_anchor',T.GARMENT,K.BODY,(S.TENSION,),'Generate hanging U-shaped fold arcs between two tension anchors.','Attachment','Compare arcs with anchor separation.','No physical drape solver.'),
    rule('garment.compression',T.GARMENT,K.BODY,(S.COMPRESSION,),'Use short alternating planes where elbow or knee anchors approach one another.','Pose and material','Inspect fold orientation at compressed joints.','General compression operator pending.'),
    rule('garment.spiral_flag',T.GARMENT,K.BODY,(S.DRAPERY,),'Distinguish spiral twist, free hanging flag and inert folds; select by attachment and movement.','Material identity','Compare fold families on sample garments.','Not a dynamic fabric simulation.'),
    rule('garment.fold_hierarchy',T.GARMENT,K.BODY,(S.TENSION,S.DRAPERY),'Select dominant, supporting and small fold groups with asymmetric spacing instead of repeating wrinkles.','Costume silhouette and focal flow','Inspect fold group areas and compare a no-fold ablation.','No fold-group optimizer implemented.'),
    rule('garment.trim_restraint',T.GARMENT,K.BODY,(S.VALVE,S.SQUARE),'Treat hardware and ornament as accents; reserve larger coherent material planes.','Focal hierarchy','Measure visible trim share of occupied pixels.','Ornate intended designs need different policy.',M.TRIM_SHARE,B.MAXIMUM,.18),
    rule('value.range',T.VALUE,K.PALETTE,(S.VALVE,S.PIXPIL),'Establish distinct dark, middle and light groups before chroma detail.','Readable form','Measure range of linear relative luminance.','Extremes are a crude proxy; inspect grayscale.',M.VALUE_RANGE,B.MINIMUM,.20),
    rule('value.plane_design',T.VALUE,K.PALETTE,(S.MANNEQUIN,S.JOINT),'Choose discrete shadow planes with deliberate edges; avoid evenly spaced pillow shading.','Form and light direction','Inspect connected value masks.','No global planar lighting optimizer.'),
    rule('color.budget',T.COLOR,K.PALETTE,(S.ABSTRACTION,S.JOINT),'Share compatible colors across material roles while preserving important contrasts.','Material and feature identity','Count unique opaque RGB colors.','Global palette target is an experimental budget.',M.PALETTE_COUNT,B.MAXIMUM,38),
    rule('color.perceptual',T.COLOR,K.PALETTE,(S.OKLAB,S.CIE),'Compare colors in a perceptual space and preserve lightness order when coalescing ramps.','Value ordering','Inspect ordered ramp lightness and distance.','OKLab is not CIEDE2000 or uniform under every condition.'),
    rule('color.gamut',T.COLOR,K.PALETTE,(S.OKLAB,),'Reduce excessive chroma before conversion to preserve intended hue and lightness.','Color relationships','Measure gamut clipping and compare ramps.','Current conversion clamps channels; chroma search pending.'),
    rule('pixel.cluster_integrity',T.PIXEL,K.CLUSTER,(S.JOINT,S.ABSTRACTION),'Merge unsupported isolated interior shade cells only within compatible semantic owners.','Protected features and silhouettes','Count same-owner interior orphan cells.', 'Some isolated accents are intentional.',M.ORPHAN_PIXELS,B.MAXIMUM,3),
    rule('pixel.outline_budget',T.PIXEL,K.CLUSTER,(S.JOINT,S.AA),'Use selective edge contrast and avoid allowing exterior ink to dominate the sprite.','Silhouette clarity','Measure outline share of visible pixels.','Threshold varies by sprite size and style.',M.OUTLINE_SHARE,B.MAXIMUM,.32),
    rule('pixel.grid_fit',T.PIXEL,K.SILHOUETTE,(S.PIXELATION,S.AA),'Optimize edge stair runs using landmark-preserving grid fitting before assigning tones.','Contour and sharp corners','Compare edge run irregularity at native scale.','Full pixelation algorithm pending.'),
    rule('pixel.banding',T.PIXEL,K.CLUSTER,(S.JOINT,),'Detect repeated parallel stair steps between neighboring value clusters; adjust only compatible edges.','Features and cluster ownership','Inspect aligned edge-run sequences.','Banding metric and repair pending.'),
    rule('pixel.selective_aa',T.PIXEL,K.CLUSTER,(S.AA,S.JOINT),'Place palette intermediate colors inside selected contour transitions without blur or fractional alpha.','Binary alpha','Inspect native edge sequences against multiple backgrounds.','Internal AA operator pending.'),
    rule('pixel.dither_intent',T.PIXEL,K.CLUSTER,(S.JOINT,),'Use ordered texture only where a material or transition needs it; keep facial cells protected.','Value and material identity','Compare dither ablation at native scale.','No automatic dithering in active route.'),
    rule('motion.contact',T.MOTION,K.GESTURE,(S.SPRITES,S.MOTION),'Construct poses with separated color-coded limb masses; lock planted foot during contact.','Identity and contact','Inspect native contact-frame sequence.','Animation not yet part of active scope.'),
    rule('motion.subpixel',T.MOTION,K.CLUSTER,(S.SUBPIXEL,S.MOTION),'Use intentional changes of cluster placement across frames to suggest small motion.','Temporal coherence','Compare consecutive native masks and palette.','No animation synthesis implemented.'),
    rule('review.native',T.REVIEW,K.CLUSTER,(S.PIXPIL,S.SAINT),'Review silhouette, values, color and 1x output before accepting magnified evidence.','Independent visual judgment','Publish native and enlarged comparisons.','No diagnostic certifies premium quality.'),
    rule('review.correction',T.REVIEW,K.FACE,(S.ABSTRACTION,S.PIXELATION),'Correct semantic causes before local pixel edits; preserve identity across revised candidates.','Immutable plan and feature identity','Compare original and corrected candidate evidence.','Only limited facial correction is active.'),
)


def applicable(request: Request) -> tuple[Principle, ...]:
    return tuple(item for item in PRINCIPLES if item.applies(request))


def resolve_guidance(request: Request) -> tuple[Guidance, ...]:
    result: list[Guidance] = []
    for item in applicable(request):
        selected = item.guidance(request)
        if selected is not None:
            result.append(selected)
    if len({item.rule for item in result}) != len(result):
        raise ValueError('Duplicate guidance identity')
    return tuple(result)
