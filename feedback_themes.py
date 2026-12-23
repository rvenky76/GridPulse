"""Group citizen feedback into service-improvement themes (Learn stage).

Rule-based on purpose: there is no real feedback yet to train a model on, and operators need to see
why a comment was put in a theme. Each theme has keyword patterns and a suggested action. A "No, it is
not fixed" answer always adds the 'not actually fixed' theme, whatever the comment says.
"""
import re

THEMES = {
 'slow or missing updates': (r"\b(no (one|body) (told|updated|called)|never (told|heard|updated)|no updates?|kept calling|had to call|called (\w+ )?(times|again)|waiting|took (too )?long|slow)\b",
                             'Send updates more often and say when the next one will come.'),
 'not actually fixed': (r"\b(still (broken|there|out|not|leaking|dark|a problem|flashing|stuck)|not fixed|(problem|issue|leak|pothole|outage) came back|broke again|out again|marked (fixed|done|complete)|wasn'?t fixed)\b",
                        'Check repairs before marking them verified; follow up on reopened reports first.'),
 'repeated or duplicate reports': (r"\b(reported (it )?(\w+ )?(times|twice|before|already)|same (problem|issue|pothole|light)|again and again|third time|second time)\b",
                                   'Link repeat reports to the open request and tell the citizen it is already known.'),
 'wrong estimate': (r"\b(estimate|eta|said it would|promised|longer than|way past|late)\b",
                    'Review repair windows for this type against recent outcomes.'),
 'safety concern': (r"\b(dangerous|unsafe|hazard|accident|almost hit|kids|children|school|dark at night)\b",
                    'Review priority rules for this type and location.'),
 'water safety': (r"\b(safe to drink|brown|cloudy|smell|taste|boil)\b",
                  'Point residents to the official water advisory; do not imply the water is safe.'),
 'positive': (r"\b(thank|thanks|great|quick|fast|helpful|appreciate|good job)\b", 'Keep doing what worked.'),
}

def themes(comment='', resolved=True, rating=None):
    """Return a list of theme names for one piece of feedback."""
    t = (comment or '').lower().replace('\u2019', "'"); found = [name for name, (p, _) in THEMES.items() if re.search(p, t)]
    if resolved is False and 'not actually fixed' not in found: found.append('not actually fixed')
    if rating is not None and rating <= 2 and not found: found.append('unhappy, no reason given')
    return found

def action(theme): return THEMES.get(theme, (None, 'Read these comments to find the reason.'))[1]
