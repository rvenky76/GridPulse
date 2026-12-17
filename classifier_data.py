"""Labeled citizen-report text for the incident classifier.

TRAINING data is generated: hand-written phrases per incident type are combined with
places, sentence templates and generic extra sentences (fixed random seed).
TEST data is a separate list of hand-written reports with different wording, typos and
mixed signals. No test sentence is produced by the training generator.
Both sets were written for this prototype; they are not real citizen reports.
"""
import random
from services import SERVICES

SERVICE_OF = {kind: service for service, kinds in SERVICES.items() for kind in kinds}

PHRASES = {
 'Power outage': ['the power is out', 'we have no electricity', 'our whole block lost power', 'the lights went out in the house',
  'no power since this morning', 'electricity cut off on our street', 'power outage in the neighborhood', 'the house has no power',
  'everything electrical stopped working', 'blackout across the area', 'lost electricity during the storm',
  'all the homes around here are dark', 'power keeps going off and on', 'electric service is down'],
 'Transformer failure': ['the transformer exploded', 'a loud bang came from the transformer', 'the transformer on the pole is sparking',
  'the transformer is smoking', 'the pole transformer blew', 'the green box transformer is humming loudly', 'the transformer caught fire',
  'a flash and a boom from the transformer', 'the transformer is leaking oil', 'the electrical box on the pole popped',
  'the pole mounted transformer is making a buzzing noise'],
 'Pothole': ['a big pothole', 'a deep pothole in the lane', 'a hole in the road', 'my tire hit a pothole', 'a huge crater in the street',
  'a pothole damaged my car', 'potholes all along the road', 'a hole opened up in the asphalt', 'cars swerving around a pothole',
  'a pothole filled with water', 'a sunken hole in the roadway'],
 'Damaged pavement': ['cracked pavement', 'the asphalt is crumbling', 'the road surface is breaking apart', 'large cracks across the road',
  'the pavement is buckled', 'an uneven road surface', 'the road is falling apart', 'broken pavement near the curb',
  'the street surface is peeling', 'ruts in the road surface', 'the road is heaving and cracked'],
 'Road obstruction': ['a fallen tree blocking the road', 'debris in the road', 'the road is blocked by a downed tree',
  'a large branch across the street', 'rocks fell onto the road', 'a mattress lying in the lane',
  'construction barrels left blocking the street', 'a mud slide covering the road', 'an abandoned car blocking the lane',
  'trash spilled across the road', 'the street is blocked'],
 'Signal outage': ['the traffic light is out', 'the traffic signal is dark', 'the stoplight is not working at all',
  'the signals are completely off at the intersection', 'no traffic lights working', 'the light at the crossing is blank',
  'the intersection lights are dead', 'the traffic signal has no power', 'the stop light is off'],
 'Signal malfunction': ['the traffic light is stuck on red', 'the signal is flashing yellow', 'the light never turns green',
  'the traffic signal is changing too fast', 'the left turn arrow is not working', 'the walk signal does not come on',
  'the traffic lights show green both ways', 'the signal timing is wrong', 'the traffic light is stuck',
  'the traffic signal keeps flashing red', 'the pedestrian button is broken'],
 'Streetlight failure': ['the streetlight is out', 'the street lamp is not working', 'the street lights are off at night',
  'the lamp post light keeps flickering', 'the street is dark because the light is broken', 'the light pole is out',
  'the streetlights stay on during the day', 'the lamp on the corner is burned out', 'the street is dark at night'],
 'Water outage': ['no water', 'the water is shut off', 'nothing comes out of the tap', 'our taps are dry', 'the water service is out',
  'we lost our water supply', 'no running water in the house', 'the water stopped working', 'the faucet has no water',
  'the whole street has no water'],
 'Water main break': ['a water main break', 'water gushing out of the street', 'a burst pipe flooding the road',
  'water shooting up from the pavement', 'a main broke and the street is flooding', 'water bubbling up through the asphalt',
  'a huge amount of water pouring from the ground', 'a broken water main', 'the street is flooding from a pipe'],
 'Low pressure': ['low water pressure', 'the water pressure is very weak', 'the shower barely trickles', 'the water is just a trickle',
  'the pressure dropped in the pipes', 'the faucet only dribbles', 'weak flow from the tap', 'the water pressure is low upstairs'],
 'Water leak': ['a water leak', 'water leaking from the meter', 'a small leak near the curb', 'a puddle that never dries from a leaking pipe',
  'water dripping from the hydrant', 'a leaking fire hydrant', 'water seeping from the sidewalk', 'the meter box is full of water',
  'a constant trickle of water down the gutter'],
}
assert set(PHRASES) == set(SERVICE_OF), 'Every incident type needs training phrases'

PLACES = ['Oak Street', 'Main and 5th', 'the school entrance', 'my house', 'Elm Avenue', 'the library', 'the bus stop',
          'Maple Drive', 'the park', 'Pine Road', 'the grocery store', 'Cedar Lane']
EXTRAS = ['Please send someone.', 'It started this morning.', 'This has been going on for two days.', 'It looks dangerous.',
          'Kids walk here every day.', 'Thanks.', 'Not sure who to call.', 'It is getting worse.']
TEMPLATES = ['{p}', '{P}.', '{P} on {place}.', 'There is {p} near {place}.', '{P} at {place}. {extra}', 'Hi, {p} by {place}. {extra}',
             '{place} - {p}', 'Reporting {p} outside {place}.', '{P}. {extra}', 'Please help, {p} on {place}.']

def training_set(per_phrase=6, seed=0):
    rng = random.Random(seed); texts, labels, seen = [], [], set()
    for kind, phrases in PHRASES.items():
        for p in phrases:
            for _ in range(per_phrase):
                t = rng.choice(TEMPLATES).format(p=p, P=p[0].upper() + p[1:], place=rng.choice(PLACES), extra=rng.choice(EXTRAS))
                if t not in seen: seen.add(t); texts.append(t); labels.append(kind)
    return texts, labels

TEST = [
 # Power outage
 ('Entire neighborhood went black about an hour ago, fridge and AC are off.', 'Power outage'),
 ('no electricty at my apartment since 6am', 'Power outage'),
 ('Our side of the street has been without power all night.', 'Power outage'),
 ('Storm knocked out power to the whole subdivision.', 'Power outage'),
 ('Lights flickered then everything shut off, neighbors too.', 'Power outage'),
 ('We lost power again, third time this week.', 'Power outage'),
 ('Power outage on Birch Ct, nothing works.', 'Power outage'),
 ('The houses on our cul-de-sac have no electric service.', 'Power outage'),
 ('My home is completely without electricity.', 'Power outage'),
 ("Outage here, can't charge phones or run the medical device.", 'Power outage'),
 # Transformer failure
 ('The transformer behind our house blew up with a huge boom.', 'Transformer failure'),
 ('Sparks coming from the transformer on the telephone pole.', 'Transformer failure'),
 ("There's smoke rising from the transformer box near the alley.", 'Transformer failure'),
 ('Transformer making a loud buzzing and crackling sound.', 'Transformer failure'),
 ('Big blue flash from the pole transformer and then a bang.', 'Transformer failure'),
 ('Oil dripping out of the transformer at the corner.', 'Transformer failure'),
 ('transfomer on fire on Willow St!!', 'Transformer failure'),
 ('Pole top transformer exploded during the storm.', 'Transformer failure'),
 ('The green utility box (transformer) is popping and hissing.', 'Transformer failure'),
 ('Transformer burst and now it is smoking.', 'Transformer failure'),
 # Pothole
 ("There's a massive pothole by the school drop-off, cars keep swerving.", 'Pothole'),
 ('Pot hole on 3rd ave about a foot deep', 'Pothole'),
 ('Hit a nasty hole in the street and blew my tire.', 'Pothole'),
 ('Several potholes have opened up after the rain on Route 9.', 'Pothole'),
 ('A deep crater in the right lane near the gas station.', 'Pothole'),
 ('Pothole by the crosswalk is getting bigger.', 'Pothole'),
 ('hole in road near bridge, really deep', 'Pothole'),
 ('My car got damaged by a pothole on Lakeview.', 'Pothole'),
 ('The pothole in front of the church fills with water when it rains.', 'Pothole'),
 ('Giant pothole in the bike lane.', 'Pothole'),
 # Damaged pavement
 ('The road surface on Hill St is crumbling into gravel.', 'Damaged pavement'),
 ('Long cracks running across the whole road.', 'Damaged pavement'),
 ('The asphalt has buckled near the railroad tracks.', 'Damaged pavement'),
 ('Pavement is broken up and uneven, bikes are slipping.', 'Damaged pavement'),
 ('Street is falling apart with chunks of asphalt loose.', 'Damaged pavement'),
 ('Deep ruts worn into the road surface by the trucks.', 'Damaged pavement'),
 ('cracked and peeling road near the mall', 'Damaged pavement'),
 ('The roadway has heaved up after the freeze.', 'Damaged pavement'),
 ('Broken pavement along the curb on Second Street.', 'Damaged pavement'),
 ('The surface of our street is badly deteriorated.', 'Damaged pavement'),
 # Road obstruction
 ('A tree came down and is blocking both lanes.', 'Road obstruction'),
 ('Big branch lying across the road after the wind storm.', 'Road obstruction'),
 ('Somebody dumped a couch in the middle of the street.', 'Road obstruction'),
 ('Rocks and mud slid onto the road near the hill.', 'Road obstruction'),
 ('A ladder fell off a truck and is in the highway lane.', 'Road obstruction'),
 ('Road is blocked by debris from the storm.', 'Road obstruction'),
 ('Construction cones left blocking the street overnight.', 'Road obstruction'),
 ('Downed limbs covering the whole road on Forest Dr.', 'Road obstruction'),
 ("There's a dead deer in the middle of the lane.", 'Road obstruction'),
 ('A stalled car has been blocking the lane all day.', 'Road obstruction'),
 # Signal outage
 ('The traffic lights at Main and Broadway are completely dark.', 'Signal outage'),
 ('Stoplight out at the highway exit, cars treating it as a four-way stop.', 'Signal outage'),
 ('No signals working at the intersection by the high school.', 'Signal outage'),
 ('traffic light dead at 5th and oak', 'Signal outage'),
 ("All the lights at the junction are off, it's chaos.", 'Signal outage'),
 ("The signal at the crosswalk isn't lit at all.", 'Signal outage'),
 ('Traffic signals went out after the storm.', 'Signal outage'),
 ('The intersection signal is blank in all directions.', 'Signal outage'),
 ('Stop lights are not working near the mall entrance.', 'Signal outage'),
 ('Signal is off and cars are backing up both ways.', 'Signal outage'),
 # Signal malfunction
 ('The light at Elm and 2nd is stuck on red for ten minutes.', 'Signal malfunction'),
 ('Traffic signal keeps blinking yellow.', 'Signal malfunction'),
 ('The left turn arrow never comes on.', 'Signal malfunction'),
 ('Both directions are getting a green light at the same time!', 'Signal malfunction'),
 ('Light changes way too quickly, only a few cars get through.', 'Signal malfunction'),
 ("The pedestrian walk signal doesn't work when you push the button.", 'Signal malfunction'),
 ('Signal stays green forever on the main road and never changes for the side street.', 'Signal malfunction'),
 ('traffic light flashing red all directions', 'Signal malfunction'),
 ('The turn signal at the intersection is out of sync.', 'Signal malfunction'),
 ("Stoplight is stuck and won't cycle.", 'Signal malfunction'),
 # Streetlight failure
 ('The streetlight in front of my house has been out for a week.', 'Streetlight failure'),
 ('Street lamps along the park path are dark at night.', 'Streetlight failure'),
 ('The light pole on the corner keeps flickering on and off.', 'Streetlight failure'),
 ('Streetlights on our block are on all day.', 'Streetlight failure'),
 ("It's pitch dark on Maple because the street light is broken.", 'Streetlight failure'),
 ('lamp post out near bus stop', 'Streetlight failure'),
 ('Several street lights burned out along the river walk.', 'Streetlight failure'),
 ('The overhead street lamp is buzzing and not lighting.', 'Streetlight failure'),
 ('Our road has no lighting at night, the bulbs are out.', 'Streetlight failure'),
 ('Parking lot light pole is not working.', 'Streetlight failure'),
 # Water outage
 ('We have had no water since this morning.', 'Water outage'),
 ('Turned on the tap and nothing came out.', 'Water outage'),
 ('No running water in the whole building.', 'Water outage'),
 ("water's off at our house, no notice was given", 'Water outage'),
 ('Our faucets are completely dry.', 'Water outage'),
 ('The water supply to our street has been cut.', 'Water outage'),
 ('No water for showers or toilets since last night.', 'Water outage'),
 ('Water service stopped working at my apartment.', 'Water outage'),
 ('Neighbors and I have no water at all.', 'Water outage'),
 ('Kitchen and bathroom taps give nothing.', 'Water outage'),
 # Water main break
 ('Water is gushing up out of the road at Pine and 4th.', 'Water main break'),
 ('A water main burst and the street is flooding.', 'Water main break'),
 ('Water spraying up through a crack in the pavement.', 'Water main break'),
 ('Huge flow of water running down the street from underground.', 'Water main break'),
 ('Looks like a broken main, water is pouring out of the ground.', 'Water main break'),
 ('pipe burst under the road, water everywhere', 'Water main break'),
 ('The intersection is flooding from a broken pipe.', 'Water main break'),
 ('Water fountaining out of the asphalt near the school.', 'Water main break'),
 ('Water main busted, road is underwater.', 'Water main break'),
 ('Water rushing out of the ground and washing away the dirt.', 'Water main break'),
 # Low pressure
 ('Water pressure has been really weak all day.', 'Low pressure'),
 ('Shower is just a trickle.', 'Low pressure'),
 ('The faucet barely puts out any water.', 'Low pressure'),
 ('low pressure on the second floor', 'Low pressure'),
 ('Water flow from the taps is very slow.', 'Low pressure'),
 ('Pressure keeps dropping when we run the washer.', 'Low pressure'),
 ('Hardly any water comes out of the hose.', 'Low pressure'),
 ('Our water pressure is way lower than usual.', 'Low pressure'),
 ('Sink only dribbles water now.', 'Low pressure'),
 ('Weak water flow throughout the house.', 'Low pressure'),
 # Water leak
 ("There's water leaking from the meter box by the sidewalk.", 'Water leak'),
 ('A fire hydrant is dripping constantly.', 'Water leak'),
 ('Water seeping up through the grass near the curb.', 'Water leak'),
 ('Small leak from the pipe at the street, puddle never dries.', 'Water leak'),
 ('Water steadily running into the gutter from somewhere.', 'Water leak'),
 ('leaking hydrant on corner of 7th', 'Water leak'),
 ('The water meter cover is full of water and overflowing.', 'Water leak'),
 ('Constant drip from the valve near the road.', 'Water leak'),
 ('Wet spot on the sidewalk that keeps growing from a leak.', 'Water leak'),
 ('Water slowly leaking out by the utility access cover.', 'Water leak'),
]
