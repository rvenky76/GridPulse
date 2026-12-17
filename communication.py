from datetime import timedelta
import math

STATUSES = ('Detected', 'Investigating', 'Crew dispatched', 'Crew on site', 'Restored')
CHANNELS = ('SMS', 'Email', 'Dashboard')

def message(incident, status, channel, as_of, household=None, confirmed=False, quality_ok=True):
    if status not in STATUSES or channel not in CHANNELS:
        raise ValueError('Unknown status or channel')
    if status == 'Restored' and not confirmed:
        raise ValueError('Explicit restoration confirmation required')
    key = incident['incident']
    if status == 'Restored':
        body = 'Restoration has been confirmed for this incident. If you still have no power, report it to your utility.'
    else:
        body = {'Detected':'A possible outage has been detected.', 'Investigating':'The reported outage is being investigated.', 'Crew dispatched':'A crew has been dispatched (simulated status).', 'Crew on site':'A crew is on site (simulated status).'}[status]
        if quality_ok:
            body += f" Estimated impact: {incident['estimated_households']} households."
            eta = incident.get('eta_minutes')
            if status in ('Investigating','Crew dispatched') and incident.get('crew') and eta is not None and math.isfinite(eta) and eta >= 0:
                body += f' Estimated crew arrival: {math.ceil(eta)} min from update time; subject to change.'
        else:
            body += ' Incident details are uncertain; impact and arrival estimates are withheld.'
        body += ' Restoration time is not confirmed.'
    if household is not None:
        body = 'Your household has a report associated with this incident. ' + body
    prefix = f'CivicSync DEMO | {key} | {as_of:%Y-%m-%d %H:%M} | '
    return dict(incident=key, household=household, channel=channel, status=status, timestamp=as_of.isoformat(), subject=f'CivicSync DEMO: {status} ({key})' if channel=='Email' else '', body=prefix+body)

def recipients(groups, incident):
    return sorted({r['household_id'] for r in groups if r['incident']==incident})

def append_history(history, record):
    if record not in history:
        history.append(record.copy())
    return history
