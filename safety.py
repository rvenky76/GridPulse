"""Emergency wording detector for citizen reports.

Rule based on purpose: it must be predictable and explainable, and it is deliberately
cautious (a false alarm costs a warning message; a miss costs much more). It looks for
immediate-danger wording such as downed power lines, gas smells, fire or smoke, injuries,
flooding around people or cars, and sinkholes. Simple negations such as "no gas smell"
are ignored. It does not replace 911 and it is not professional safety guidance.
"""
import re

# (type, label, advice, patterns)
HAZARDS = [
 ('power_line', 'Downed or sparking power line or wire',
  'Stay far away from fallen lines and anything touching them. Treat every wire as live. Call 911.',
  [r"\b(down(ed)?|fallen|fell|broken|snapped|dangling|hanging|sparking|arcing|live)\b[^.!?]{0,25}\b(power ?lines?|wires?|cables?|electrical lines?|electric lines?)\b",
   r"\b(power ?lines?|wires?|cables?)\b[^.!?]{0,25}\b(down|fell|fallen|on the (ground|road|street|car)|sparking|arcing|dangling|hanging)\b",
   r"\b(sparks?|sparking|arcing)\b",
   r"\btransformer\b[^.!?]{0,25}\b(fire|burning|smoking|smoke|exploded|exploding|blew up)\b"]),
 ('gas', 'Possible gas leak',
  'Leave the area. Do not use switches, phones or flames nearby. Call 911 or your gas utility from a safe distance.',
  [r"\bgas\b[^.!?]{0,20}\b(smell|smells|smelling|leak|leaking|odou?r)\b",
   r"\bsmell(s|ing)?\b[^.!?]{0,15}\bgas\b", r"\brotten eggs?\b"]),
 ('fire', 'Fire or smoke',
  'Move away from the area and call 911.',
  [r"\b(on fire|fire|burning|flames?|smoke|smoking)\b"]),
 ('injury', 'Someone may be hurt',
  'Call 911 now. Do not move anyone who may be seriously hurt unless they are in immediate danger.',
  [r"\b(injur(ed|y|ies)|hurt|bleeding|unconscious|trapped|crash(ed)?|accident|collision|ambulance)\b"]),
 ('flood', 'Flooding around people, vehicles or buildings',
  'Do not walk or drive through floodwater. Call 911 if anyone is in danger.',
  [r"\b(flood(ed|ing)?|water (is )?rising|submerged)\b[^.!?]{0,30}\b(cars?|vehicles?|house|houses|home|homes|people|basement|kids?|children)\b",
   r"\b(cars?|vehicles?|house|houses|home|homes|people|basement)\b[^.!?]{0,30}\b(flooded|flooding|submerged|underwater)\b"]),
 ('collapse', 'Sinkhole or collapse',
  'Keep people and vehicles away from the edge. Call 911 if anyone is in danger.',
  [r"\bsink ?holes?\b", r"\b(road|bridge|street|pavement|sidewalk)\b[^.!?]{0,15}\b(collaps(ed|ing)|caved|cave-in)\b"]),
]

# Words that are not emergencies even though they contain trigger words.
IGNORE = [r"\bfire (hydrants?|stations?|departments?|trucks?|lanes?)\b", r"\bsmoke (detectors?|alarms?)\b"]
NEGATION = re.compile(r"\b(no|not|without|never|nothing|isn't|aren't|don't|doesn't|didn't|wasn't|haven't)(\s+\w+){0,2}\s*$")

DEFAULT_MESSAGE = 'This may be dangerous. If anyone is hurt or in immediate danger, call 911 now.'

def _clean(text):
    t = text.lower().replace('\u2019', "'")
    for p in IGNORE: t = re.sub(p, ' ', t)
    return t

def check(text):
    """Return dict(emergency, hazards=[{type,label,advice}], message)."""
    t = _clean(text or ''); found = []
    for kind, label, advice, patterns in HAZARDS:
        for p in patterns:
            hit = next((m for m in re.finditer(p, t) if not NEGATION.search(t[max(0, m.start() - 30):m.start()])), None)
            if hit:
                found.append(dict(type=kind, label=label, advice=advice)); break
    return dict(emergency=bool(found), hazards=found, message=DEFAULT_MESSAGE if found else '')
