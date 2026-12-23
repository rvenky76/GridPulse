"""Seed a cohesive St. Louis City & West County demonstration dataset into GridPulse.sqlite3.

Run:  py seed_demo.py
Populates:
  - 10 regional crew bases across West County (Chesterfield, Town & Country, Ballwin,
    Maryland Heights, Creve Coeur) and St. Louis City (Downtown, Midtown, Grand Center, South City)
  - Connected open citizen incidents with real GPS coordinates (storm downed power line,
    hospital-corridor water main break, deduplicated school-zone pothole pair, dark traffic
    signal, category-conflict human review case, and a reopened failed repair)
  - 15 verified closed reports with realistic citizen feedback comments spanning all
    feedback themes so LEARN displays meaningful operational insights with zero empty rows.
"""
from datetime import datetime, timedelta, timezone
import impact
import mobile_api as mob


def seed():
    now = datetime.now(timezone.utc)
    with mob.connect() as c:
        c.execute('DELETE FROM crews')
        c.executemany('INSERT INTO crews VALUES (?,?,?,?,1)', impact.DEFAULT_CREWS)
        c.execute('DELETE FROM incidents')

    def add_report(desc, loc, lat, lon, category='Not sure', minutes_ago=35, channel='web'):
        r = mob._create_report(desc, loc, category, lat, lon, channel)
        created = (now - timedelta(minutes=minutes_ago)).isoformat()
        with mob.connect() as c:
            stored = mob.get(c, r['id'])
            stored['created'] = created
            mob.save(c, stored)
        return r['id']

    # 1. Verified historical reports with rich citizen feedback for LEARN tab
    closed_feedback = [
        ('Whole neighborhood lost electricity after transformer bang', 'Chesterfield Pkwy W & Wild Horse Creek Rd', 38.6634, -90.5765,
         5, 'Thanks! Crew E1 arrived fast and the 20-minute arrival update kept our family calm during the storm.'),
        ('Power went out across three streets during windstorm', 'Clayton Rd & Woods Mill Rd, Town & Country', 38.6370, -90.4648,
         3, 'Crew restored power quickly, but the restoration update took too long and arrived late after lights came back.'),
        ('Downed tree limb knocked out street power', 'Market St & Tucker Blvd, Downtown St. Louis', 38.6274, -90.1990,
         5, 'Great response speed, appreciate the clear safety advice while we waited for the electric crew.'),
        ('No electricity in apartment building', 'Grand Blvd & Lindell Blvd, Midtown', 38.6350, -90.2332,
         2, 'We were waiting three hours with no updates and had to call twice to ask for an ETA.'),
        ('Deep pothole in right lane near intersection', 'Dorsett Rd & McKelvey Rd, Maryland Heights', 38.7128, -90.4295,
         5, 'Neighbors reported the same pothole twice before, glad GridPulse linked them together and got it patched fast!'),
        ('Cracked sunken pavement shaking cars', 'Tower Grove Ave & Arsenal St, South City', 38.5982, -90.2428,
         3, 'Repair took way past the initial estimate promised on screen, though the patch itself is solid.'),
        ('Fallen tree branch blocking bike lane and curb', 'Kingshighway Blvd & Forest Park Ave', 38.6352, -90.2640,
         5, 'Quick cleanup, thank you for clearing the road before rush hour!'),
        ('Large pothole near elementary crosswalk', 'Clayton Rd & Schoettler Rd, Chesterfield', 38.6160, -90.5322,
         4, 'Glad it is fixed now—that crater by the school crosswalk was dangerous for kids walking.'),
        ('Streetlight out at dark curve by bus stop', 'Baxter Rd & Wild Horse Creek Rd, Chesterfield', 38.6590, -90.5580,
         4, 'Helpful updates. That corner was dark at night near the school bus stop so fixing the bulb mattered.'),
        ('Traffic signal stuck on red for eastbound lane', 'Olive Blvd & Fee Fee Rd, Creve Coeur', 38.6730, -90.4310,
         5, 'Fast traffic crew dispatch, intersection was flowing normally within an hour.'),
        ('Flashing yellow signal out after storm', 'Manchester Rd & Holloway Rd, Ballwin', 38.5912, -90.5210,
         3, 'Took longer than the estimate said it would, we waited past the window before anyone arrived.'),
        ('Water main leaking across sidewalk into gutter', 'Woods Mill Rd & Clayton Rd, Town & Country', 38.6365, -90.4655,
         4, 'Water pressure is back, thank you, though water looked cloudy at first so we checked if we needed to boil.'),
        ('No water from kitchen or bathroom taps', 'Creve Coeur Mill Rd & Olive Blvd', 38.6760, -90.4610,
         5, 'Quick repair by the water utility crew and very clear status steps.'),
        ('Very low water pressure on upper floor all morning', 'Arsenal St & Grand Blvd, South City', 38.5988, -90.2385,
         4, 'Appreciate the honest typical repair window instead of guessing a single hour.'),
        ('Leaking water valve by curb', 'Clarkson Rd & Baxter Rd, Chesterfield', 38.6110, -90.5540,
         2, 'Nobody updated the ticket while we were waiting all afternoon, slow status communication.'),
    ]

    for idx, (desc, loc, lat, lon, rating, comment) in enumerate(closed_feedback):
        rid = add_report(desc, loc, lat, lon, minutes_ago=1440 - idx * 45)
        with mob.connect() as c:
            mob.apply_update(c, rid, 'Assessed', actor='Operations triage')
            mob.apply_update(c, rid, 'In progress', actor='Field crew')
            mob.apply_update(c, rid, 'Verified', verified=True, actor='Field supervisor')
        mob.feedback(rid, mob.Feedback(resolved=True, rating=rating, comment=comment))

    # 2. Reopened Follow-up report (demonstrates citizen VERIFY safeguard)
    reopened_id = add_report(
        'Left-turn traffic signal stuck flashing red all morning',
        'Manchester Rd & Weidman Rd, Ballwin',
        38.5924, -90.4958,
        minutes_ago=240,
    )
    with mob.connect() as c:
        mob.apply_update(c, reopened_id, 'Assessed', actor='Traffic operations')
        mob.apply_update(c, reopened_id, 'Verified', verified=True, actor='Traffic crew T1')
    mob.feedback(
        reopened_id,
        mob.Feedback(
            resolved=False,
            rating=2,
            comment='Signal was marked fixed yesterday afternoon, but the left-turn light is still broken and stuck flashing red.',
        ),
    )

    # 3. Active open incidents telling one connected regional story
    # A. Human-review safeguard (citizen picked Water services for a road pothole -> conflict flagged!)
    add_report(
        'Huge pothole in the middle of the lane popping tires',
        'Olive Blvd & Craig Rd, Creve Coeur',
        38.6742, -90.4430,
        category='Water services',
        minutes_ago=95,
    )

    # B. Major corridor traffic signal outage
    sig_id = add_report(
        'Traffic light completely dark all four ways at busy intersection',
        'Clarkson Rd & Clayton Rd, Ellisville',
        38.6258, -90.5632,
        minutes_ago=70,
    )
    with mob.connect() as c:
        mob.apply_update(c, sig_id, 'Repair scheduled', actor='Traffic operations')

    # C. Deduplicated school-zone pothole pair (different street spellings: "Birch St & 9th" vs "Birch Street and 9th Street")
    pot1 = add_report(
        'Big pothole right in front of the school entrance drop-off lane',
        'Birch St & 9th',
        38.6155, -90.5330,
        minutes_ago=55,
    )
    with mob.connect() as c:
        mob.apply_update(c, pot1, 'Assessed', actor='Public works triage')
    add_report(
        'Deep pothole by the school entrance jarring cars at drop-off',
        'Birch Street and 9th Street',
        38.6156, -90.5331,
        minutes_ago=40,
    )

    # D. Hospital-corridor water main break + nearby household water outage (grouped + +15 critical facility boost)
    wat1 = add_report(
        'Water gushing up through street pavement outside hospital entrance',
        "Woods Mill Rd & Conway Rd (St. Luke's Corridor)",
        38.6545, -90.4486,
        minutes_ago=30,
    )
    with mob.connect() as c:
        mob.apply_update(c, wat1, 'Assessed', actor='Water utility dispatch')
    add_report(
        'No water coming from any tap in our house near Conway and Woods Mill',
        'Conway Rd & Woods Mill Rd, Chesterfield',
        38.6539, -90.4491,
        minutes_ago=22,
    )

    # E. Critical electrical storm emergency cluster (Baxter Rd & Clayton Rd, Chesterfield + SMS report)
    add_report(
        'Our whole block lost electricity after a loud pop on Baxter',
        'Baxter Rd & Clayton Rd, Chesterfield',
        38.6270, -90.5197,
        minutes_ago=14,
        channel='sms',
    )
    add_report(
        'Sparking downed power line and blown transformer knocked out electricity',
        'Baxter Rd & Clayton Rd, Chesterfield',
        38.6266, -90.5202,
        minutes_ago=6,
        channel='web',
    )

    with mob.connect() as c:
        reports = mob.all_reports(c)
        q = []
        seen = {}
        for a in mob.analysis(c).values():
            seen[a['incident']] = a
        q = sorted(seen.values(), key=lambda a: (-a['score'], a['incident']))
    print(f'Seeded {len(reports)} total reports ({len(q)} active incident clusters in priority queue):')
    for a in q:
        print(f"  [{a['level']:8s} {a['score']:3d}] {a['kind'] or 'Review':20s} | reports={a['reports']} | crew={a['crew']} ({a.get('arrival_min')}m) | facility={a.get('facility')}")


if __name__ == '__main__':
    seed()
