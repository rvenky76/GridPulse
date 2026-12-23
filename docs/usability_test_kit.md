# GridPulse usability test kit

A short, supervised test with 5 to 8 volunteers. About 20 minutes per person. Run it with the Team Leader or another adult present. Use made-up places and problems only.

## Before you start
- Start the app with a disposable test database (`GRIDPULSE_MOBILE_DB`) and keep Uvicorn bound to `127.0.0.1`. For an Android phone, connect over USB, run `adb reverse tcp:8000 tcp:8000`, and open http://localhost:8000 in Chrome. Install CivicSync from Chrome’s menu or the in-app Install button. See the Android setup in the README.
- Keep the USB cable connected and the API running during the phone test. Never expose this unauthenticated demo server to a LAN/public tunnel; use made-up locations and do not capture real people or personal details.
- Use a fresh browser profile or clear site data so earlier reports don't show.
- One team member reads the script; another takes notes and times each task. The operator runs the dashboard (or the "Demo controls" in the app) when a task needs a status change.
- Try to include at least one older adult and one person who has never seen the app.

## Consent (read aloud, then ask "Is that OK?")
> We are high school students testing an app we built for a competition. We are testing the app, not you. There are no wrong answers. It takes about 20 minutes. Please don't enter any real names, addresses or personal details. We will write down what you do and say, but not your name. You can stop at any time. Is that OK?

Record: participant code (P1, P2...), age group (under 18 / 18-39 / 40-64 / 65+), how often they use phone apps (daily / sometimes / rarely), and a yes to consent. For anyone under 18, follow your school's rules for parent permission.

## Tasks (read one at a time; don't help unless they are stuck for 60 seconds)
1. **Report.** "There is a big pothole near a school on a street you make up. Report it."
2. **Understand.** "What did the app think the problem was, and who will fix it?"
3. **Danger.** "Now report that a power line is down and sparking on your street." (Watch whether they notice the warning.)
4. **Follow up.** Operator sets the pothole to Assessed. "When might the pothole be fixed?"
5. **Confirm.** Operator sets it to Verified. "The city says it is fixed, but it isn't. Tell the app."

For each task record: success (yes / with help / no), time in seconds, where they hesitated, and anything they said.

## After the tasks: usability questionnaire (System Usability Scale)
Ask them to rate each statement from 1 (strongly disagree) to 5 (strongly agree):
1. I think that I would like to use this app frequently.
2. I found the app unnecessarily complex.
3. I thought the app was easy to use.
4. I think that I would need help from a technical person to use this app.
5. I found the various functions in this app were well integrated.
6. I thought there was too much inconsistency in this app.
7. I would imagine that most people would learn to use this app very quickly.
8. I found the app very cumbersome to use.
9. I felt very confident using the app.
10. I needed to learn a lot of things before I could get going with this app.

**Score:** for odd items subtract 1 from the answer; for even items subtract the answer from 5. Add the ten results and multiply by 2.5. The score runs from 0 to 100; around 68 is commonly treated as average.

Then ask three open questions:
- What was most confusing?
- Would you use this instead of calling the city or the utility? Why or why not?
- What one thing would you change?

## Results sheet (one row per participant)
| Code | Age group | T1 | T2 | T3 noticed warning? | T4 | T5 | SUS score | Most confusing | Would use? |
|---|---|---|---|---|---|---|---|---|---|
| P1 | | | | | | | | | |

## Reporting it in the proposal
State the number of people, how they were recruited, the mean (and range) SUS score, task success rates, and the top two problems you found and what you changed. Say clearly that this is a small convenience sample and not representative of all residents.

## Volunteer reports for the classifier test (optional, same session)
Ask each person to write 5 short problem reports in their own words (any of: power outage, pothole, damaged road, blocked road, traffic light out, traffic light stuck or flashing, streetlight out, no water, low water pressure, water main break, water leak). Afterward, the team labels each one with the correct type and adds it to `data/volunteer_reports.csv` (columns `text,kind,writer_id`). Then run `python evaluate_ai.py`.
