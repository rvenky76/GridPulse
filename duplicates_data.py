"""Pairs of reports for evaluating duplicate detection.

Each pair is (existing_report, new_report, is_duplicate). A report is
(description, location, (lat, lon) or None). `age_hours` is how old the existing report is.
Hand-written for this prototype; not real data. DEV was used while building the scoring
rules; TEST was written afterwards and not used to change any weight or threshold.
"""
OAK = (38.6300, -90.4500)
FAR = (38.6420, -90.4700)        # about 2 km from OAK

def P(a, b, dup, age_hours=3):
    return dict(a=a, b=b, dup=dup, age_hours=age_hours)

DEV = [
 # duplicates
 P(('Pothole in the road near the school', 'Oak St and 5th', None), ('big hole in the road by the school, cars avoid it', 'Oak Street & 5th Street', None), True),
 P(('No power since this morning', 'Maple Drive', None), ('our street has no electricity', 'Maple Dr', None), True),
 P(('Traffic light is out', 'Main St and Broadway', None), ('the signal at Main and Broadway is dark', 'Main Street and Broadway', None), True),
 P(('Water gushing from the road', 'My current location', OAK), ('burst water main flooding the street', 'My current location', (38.6303, -90.4502)), True),
 P(('Streetlight is out', '12 Cedar Lane', None), ('street lamp on Cedar Ln not working', 'Cedar Ln', None), True),
 P(('Big pothole', 'Elm Avenue', None), ('huge pothole damaged my car', 'Elm Ave', None), True),
 # not duplicates
 P(('Big pothole near the school', 'Oak Street', None), ('large pothole in the lane', 'Pine Road', None), False),
 P(('Pothole by the school', 'Oak Street', None), ('traffic light is out', 'Oak Street', None), False),
 P(('Water main burst', 'My current location', OAK), ('water main burst', 'My current location', FAR), False),
 P(('Streetlight is out', '100 Cedar Lane', None), ('streetlight is out', '400 Cedar Lane', None), False),
 P(('No water at all', 'Elm Avenue', None), ('water pressure is very low', 'Elm Avenue', None), False),
 P(('Traffic light stuck on red', 'Main and 5th', None), ('traffic light stuck on red', 'Main and 6th', None), False),
]

TEST = [
 # duplicates: different wording and different spelling of the same place
 P(('Huge pothole in front of the school', 'Oak St & 5th', None), ('pothole by the school entrance, cars swerving', 'Oak Street and 5th Street', None), True),
 P(('No power on our street since 6am', 'Maple Drive', None), ('power is out in the whole block', 'maple dr', None), True),
 P(('traffic light is out', 'Main St and Broadway', None), ('Signal at Main and Broadway is completely dark', 'Main Street & Broadway', None), True),
 P(('water main burst, street flooding', 'My current location', OAK), ('water gushing up from the road', 'My current location', (38.6304, -90.4503)), True),
 P(('fallen tree blocking the road', 'Pine Rd near the library', None), ('big tree down across the street', 'Pine Road', None), True),
 P(('streetlight out for a week', '12 Cedar Lane', None), ('the street light on cedar lane is dead', 'Cedar Ln', None), True),
 P(('no water coming from taps', 'Elm Avenue', None), ('our taps are dry', 'Elm Ave', None), True),
 P(('deep pothole damaged my tire', 'Lakeview Blvd', (38.6412, -90.4620)), ('pot hole on lakeview boulevard', 'Lakeview Boulevard', (38.6414, -90.4623)), True),
 P(('traffic signal stuck on red', 'Route 9 and Cherry', None), ('the light never turns green at the intersection', 'Rt 9 & Cherry', None), True),
 P(('transformer exploded', 'Birch Court', None), ('loud bang and sparks from the pole transformer', 'birch ct', None), True),
 P(('water leaking from the hydrant', '7th Street corner', None), ('hydrant is leaking constantly', '7th St', None), True),
 P(('cracked pavement along the curb', 'Second Street', None), ('the asphalt is crumbling', '2nd St', None), True),
 P(('big pothole', 'Walnut Street', None), ('pothole', 'Walnut Street', None), True),
 P(('power is out', 'Hickory Lane', None), ('the lights went out in the house', 'Hickory Lane', None), True),
 # not duplicates
 P(('Big pothole near the school', 'Oak Street', None), ('huge pothole in the road', 'Elm Avenue', None), False),
 P(('pothole by the school', 'Oak Street', None), ('traffic light is out', 'Oak Street', None), False),
 P(('pothole in the road', 'Pine Road', None), ('fallen tree blocking the road', 'Pine Road', None), False),
 P(('water main burst', 'My current location', OAK), ('water main burst', 'My current location', FAR), False),
 P(('streetlight out', '100 Cedar Lane', None), ('streetlight out', '400 Cedar Lane', None), False),
 P(('traffic light stuck on red', 'Main and 5th', None), ('traffic light stuck on red', 'Main and 6th', None), False),
 P(('no water', 'Elm Avenue', None), ('low water pressure', 'Elm Avenue', None), False),
 P(('no water', 'Elm Avenue', None), ('no water at all', 'Elm Court', None), False),
 P(('transformer exploded', 'Birch Court', None), ('power outage on our street', 'Birch Court', None), False),
 P(('pothole', 'Oak Street', OAK), ('pothole', 'Oak Street', FAR), False),
 P(('power is out', 'Maple Drive', None), ('power is out', 'Walnut Street', None), False),
 P(('traffic light is out', 'Main and Broadway', None), ('streetlight is out', 'Main and Broadway', None), False),
 P(('pothole', 'First Street', None), ('pothole', 'Third Street', None), False),
 P(('no water', 'Lakeview Boulevard', None), ('no water', 'Lakeview Boulevard', None), False, age_hours=1500),
]
