# Whitelist labels, naruto-sharingan-p2-s3 (exec'd by gen_p2s3.py before plan_p2s3.py).
# Every frame below was looked at on the contact sheets in build/copycat/naruto-sharingan-p2-s3/look/ (ids printed on them).
# Labels already written by the earlier editors are inherited (minus their forced crops / beat ranges); NEW holds the rest.
import glob as _glob

_INH = {}
for _f in sorted(_glob.glob(str(ROOT / 'copycat/projects/*/whitelist.json'))):
    if P.name in _f:
        continue
    for _k, _v in json.load(open(_f)).items():
        if _k[:3] in ('nr_', 'ns_'):
            _INH[_k] = _v


def L(scene, time, who, expr, scale, note, ok=True, **kw):
    d = dict(scene=scene, time=time, who=who, expression=expr, scale=scale, ok_as_night=ok, note=note)
    d.update(kw)
    return d


NEW = {
    # ---- Chapter IX: the night Sasuke leaves
    'nr_0242': L('uchiha_flashback', 'day', ['uchiha_family', 'sasuke', 'itachi'], 'neutral', 'wide', 'Uchiha family portrait, sepia (Fugaku, Mikoto, Itachi, small Sasuke)'),
    'nr_0909': L('forest_of_death', 'day', ['sakura', 'sasuke'], 'shock', 'closeup', 'Sakura crying out, Sasuke beside her (crop Sakura)'),
    'nr_0934': L('neutral_portrait', 'night', ['sakura', 'sasuke'], 'sad', 'closeup', 'the thank-you: Sasuke behind Sakura, white light'),
    'nr_0963': L('neutral_portrait', 'day', ['sakura', 'sasuke'], 'sad', 'medium', 'Sakura hugs Sasuke from behind, white background (memory)'),
    'nr_1647': L('neutral_portrait', 'night', ['sakura', 'sasuke'], 'sad', 'closeup', 'Sakura in tears, Sasuke behind her looking down, dark'),
    'nr_2656': L('village_day', 'day', ['sakura', 'sasuke'], 'sad', 'wide', 'stone bench from above, Sakura and Sasuke (graded night)'),
    'nr_0413': L('village_night', 'night', ['sound_four', 'sasuke'], 'neutral', 'wide', 'five silhouettes against a huge moon'),
    'nr_0962': L('village_night', 'night', ['sound_four', 'sasuke'], 'neutral', 'wide', 'five silhouettes before the moon (variant)'),
    'nr_2562': L('village_day', 'day', ['sound_four'], 'smile', 'wide', 'the Sound Four crouched on a wall (graded night)'),
    'nr_2564': L('forest', 'night', ['sound_four'], 'neutral', 'closeup', 'Tayuya under her cap'),
    'nr_2569': L('forest', 'day', ['sound_four'], 'smile', 'medium', 'Jirobo, curse-mark stripes'),
    'nr_2577': L('forest', 'day', ['sound_four'], 'smile', 'medium', 'Kidomaru with Sticky Gold in four hands'),
    'nr_2576': L('forest', 'day', ['sound_four'], 'shout', 'medium', 'Kidomaru spits golden thread'),
    'nr_2585': L('forest', 'day', ['sound_four'], 'smile', 'closeup', 'Sakon, curse-mark stripes'),
    'nr_0426': L('forest', 'day', ['naruto', 'sound_four'], 'hurt', 'medium', 'Tayuya punches Naruto (12)'),
    # ---- Chapter X: the retrieval team
    'nr_1811': L('forest', 'day', ['shikamaru'], 'neutral', 'closeup', 'Shikamaru in the chunin vest, trees'),
    'nr_1434': L('neutral_portrait', 'day', ['shikamaru'], 'neutral', 'closeup', 'Shikamaru in the chunin vest, plain background'),
    'nr_1804': L('neutral_portrait', 'interior', ['shikamaru'], 'neutral', 'closeup', 'Shikamaru close, bored'),
    'nr_2582': L('forest', 'day', ['akamaru'], 'smile', 'medium', 'Akamaru in the forest'),
    'nr_1455': L('village_day', 'day', ['naruto', 'shikamaru', 'neji', 'choji', 'kiba', 'akamaru'], 'neutral', 'wide', 'the retrieval team lined up before the gate'),
    'nr_2258': L('village_day', 'day', ['naruto', 'shikamaru', 'neji', 'choji', 'kiba', 'akamaru'], 'neutral', 'wide', 'the retrieval team from above at the gate'),
    'nr_0244': L('object', 'day', ['shikamaru'], 'neutral', 'wide', 'Shikamaru in a formation diagram, silhouette'),
    'nr_0091': L('forest', 'day', ['naruto', 'shikamaru', 'neji', 'choji', 'kiba'], 'neutral', 'wide', 'the team walks away into the forest'),
    'nr_0510': L('forest', 'day', [], 'neutral', 'wide', 'Jirobo\'s earth dome from above'),
    'nr_2615': L('forest', 'day', ['sound_four'], 'smile', 'wide', 'Jirobo draining chakra, blue glow'),
    'nr_0040': L('object', 'day', ['naruto', 'shikamaru', 'neji', 'choji', 'kiba', 'sound_four'], 'neutral', 'wide', 'cutaway of the earth dome with the team inside'),
    'nr_2567': L('forest', 'day', ['choji', 'sound_four'], 'shout', 'wide', 'Choji\'s human boulder rolls at Jirobo'),
    'nr_2613': L('forest', 'day', ['naruto', 'shikamaru', 'choji', 'kiba', 'sound_four'], 'neutral', 'wide', 'the team from behind facing Jirobo across a trench'),
    'nr_2614': L('forest', 'day', ['choji', 'sound_four'], 'shout', 'medium', 'Jirobo grabs Choji, motion blur'),
    'nr_2572': L('forest', 'day', ['choji'], 'hurt', 'wide', 'Choji face-down in a crater after the fight'),
    'nr_2579': L('forest', 'day', ['sound_four'], 'smile', 'medium', 'Kidomaru draws the golden bow among threads'),
    'nr_1504': L('forest', 'day', ['neji'], 'hurt', 'closeup', 'Neji bloodied, an arrow just past him'),
    'nr_2595': L('neutral_portrait', 'day', ['sound_four'], 'smile', 'closeup', 'Kidomaru close, grin (no mark)'),
    'nr_1500': L('forest', 'day', ['neji'], 'determined', 'medium', 'Neji sends chakra through Kidomaru\'s thread'),
    'nr_2627': L('forest', 'day', ['sound_four'], 'neutral', 'wide', 'Tayuya plays her flute on a branch, notes in the air'),
    'nr_2601': L('forest', 'day', ['sound_four'], 'neutral', 'wide', 'Tayuya\'s three Doki in red mist'),
    'nr_0558': L('forest', 'day', ['shikamaru'], 'shock', 'medium', 'Shikamaru caught in the flute genjutsu, red'),
    'nr_2586': L('forest', 'day', ['sound_four'], 'smile', 'closeup', 'Tayuya plays the flute, curse marks'),
    'nr_2628': L('forest', 'day', ['sound_four'], 'smile', 'medium', 'Tayuya\'s fingers on the flute'),
    'nr_0093': L('forest', 'day', ['naruto', 'shikamaru'], 'shout', 'medium', 'Naruto slaps Shikamaru\'s back'),
    'nr_2584': L('forest', 'day', ['kiba', 'sound_four'], 'hurt', 'medium', 'Ukon grows out of Kiba\'s side'),
    'nr_2583': L('forest', 'day', ['kiba', 'akamaru', 'sound_four'], 'shout', 'medium', 'Kiba and Akamaru, the two-headed wolf'),
    'nr_1226': L('forest', 'day', ['shikamaru', 'sound_four'], 'determined', 'medium', 'Shikamaru\'s shadow holds Tayuya'),
    'nr_0567': L('forest', 'day', ['sound_four'], 'shock', 'closeup', 'a shadow hand at Tayuya\'s throat'),
    'nr_2609': L('forest', 'day', ['kimimaro'], 'calm', 'closeup', 'Kimimaro portrait, mountains'),
    'nr_2581': L('forest', 'day', ['kimimaro'], 'calm', 'closeup', 'Kimimaro close, calm, forest'),
    'nr_2589': L('forest', 'day', ['kimimaro'], 'calm', 'medium', 'Kimimaro, bones growing out of him, sky'),
    'nr_2599': L('forest', 'day', ['kimimaro'], 'calm', 'medium', 'Kimimaro, bones out of chest and shoulders'),
    'nr_2591': L('forest', 'day', ['kimimaro'], 'angry', 'wide', 'Kimimaro swings a bone sword'),
    'nr_0100': L('forest', 'day', ['kimimaro', 'naruto_clones'], 'calm', 'medium', 'Kimimaro cuts through Naruto clones'),
    'nr_2597': L('forest', 'day', ['kimimaro'], 'calm', 'closeup', 'Kimimaro portrait'),
    'nr_0521': L('forest', 'day', ['kimimaro', 'rock_lee'], 'calm', 'medium', 'Kimimaro, bones out, strikes at Lee'),
    'nr_0522': L('forest', 'day', ['kimimaro', 'rock_lee'], 'shout', 'medium', 'Lee\'s flying kick meets Kimimaro'),
    'nr_2600': L('forest', 'day', ['rock_lee'], 'determined', 'wide', 'Lee faces Kimimaro\'s bone forest'),
    'nr_2629': L('valley', 'day', [], 'neutral', 'wide', 'a waterfall in mist between cliffs (before the statues)'),
    # ---- Chapter XI: the Valley of the End
    'nr_2602': L('valley', 'day', [], 'neutral', 'wide', 'Valley of the End: the two statues and the waterfall'),
    'nr_2616': L('valley', 'day', [], 'neutral', 'wide', 'the statues and the waterfall, blue sky'),
    'nr_1293': L('uchiha_flashback', 'night', ['kurama'], 'angry', 'wide', 'Madara on the Nine-Tails against Hashirama, moon (memory)'),
    'nr_0446': L('object', 'day', ['sasuke'], 'determined', 'closeup', 'Sasuke\'s hands pulling wires'),
    # ---- Chapter XII
    'nr_1574': L('hospital', 'interior', ['neji'], 'hurt', 'medium', 'Neji being healed, green chakra'),
    'nr_1225': L('hospital', 'interior', ['shikamaru'], 'sad_cry', 'closeup', 'Shikamaru crying in the hospital corridor'),
    'nr_0492': L('hospital', 'interior', ['shikamaru'], 'sad_cry', 'closeup', 'Shikamaru crying, close'),
}
FIX = {   # inherited labels re-described for this segment
    'nr_1089': L('valley', 'day', ['sasuke', 'naruto'], 'neutral', 'wide', 'Sasuke from behind on the Uchiha statue\'s head, Naruto far off across the water'),
    'nr_0709': L('valley', 'day', ['kakashi', 'naruto'], 'sad', 'closeup', 'Kakashi holds Naruto in the rain, the scratched headband in his hand'),
    'nr_1265': L('object', 'day', ['sasuke'], 'angry', 'closeup', 'Sasuke\'s Sharingan, extreme close-up'),
    'nr_0447': L('neutral_portrait', 'day', ['naruto'], 'calm', 'closeup', 'Naruto lying on his side, looking up (graded rain)'),
}
LAB = {}
for _k, _v in _INH.items():
    _d = {kk: vv for kk, vv in _v.items() if kk not in ('crop_only', 'only', 'crops', 'maxz')}
    LAB[_k] = _d
LAB.update(NEW)
LAB.update(FIX)

# ---- eye continuity: tomoe only where the eye is open, the pinwheel only from b165
EYE_OPEN = ["b028..b035", "b057", "b062..b063", "b075..b078", "b087..b099", "b161..b165"]
EYE_MK = ["b165..b168", "b175", "b190"]
GRID_EXTRA = []
# clone grids (b036 night flood of memories, b057 red-eyed clones, b089 shadow clones): only these Naruto frames may fill them
GRID_OPEN = ["b030", "b057", "b089"]          # the eye is open: ns_ panels only (plus crowds too small to see an eye)
GRID_SHUT = ["b036", "b127"]                  # the eye is shut: blue-eyed close-ups only
GRID_CROWD = {"nr_1109", "nr_1061", "nr_0029", "nr_0065", "nr_0060", "nr_0534"}
GRID_FACE = {"nr_1183", "nr_0342", "nr_1552", "nr_1187", "nr_1186", "nr_2633", "nr_1535", "nr_0389"}
GRID_NS = {"ns_0023", "ns_0024", "ns_0003", "ns_0028", "ns_0039", "ns_0012"}


def _without(beats):
    gi = sorted(ORDER.index(b) for b in beats)
    rng, s0 = [], 0
    for i in gi:
        if i > s0:
            rng.append(ORDER[s0] + ".." + ORDER[i - 1])
        s0 = i + 1
    if s0 < len(ORDER):
        rng.append(ORDER[s0] + ".." + ORDER[-1])
    return rng


NO_GRID = {}
for _k, _v in LAB.items():
    if not _k.startswith('nr_') or _k in GRID_CROWD or not any(w in ('naruto', 'naruto_clones') for w in _v.get('who', [])):
        continue
    NO_GRID[_k] = _without(GRID_OPEN) if _k in GRID_FACE else _without(GRID_OPEN + GRID_SHUT)
GRID_EXTRA += sorted(GRID_CROWD | GRID_FACE | GRID_NS)
