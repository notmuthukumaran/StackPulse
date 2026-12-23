def explain(error):
    error = error.lower()
    if 'certificate' in error: return 'Check certificate expiry, issuer chain and trusted CA configuration. Keep TLS verification enabled.'
    if '503' in error: return 'Check hosting availability, maintenance, worker status and server logs.'
    if '500' in error: return 'Review application exception logs and database connectivity.'
    if '404' in error: return 'Verify the endpoint path and routing configuration.'
    if 'timeout' in error or 'timed out' in error: return 'Check network connectivity and server response latency.'
    return 'Check endpoint configuration, DNS, connectivity and application logs.'

def health_score(checks):
    if not checks: return None
    passed = [c for c in checks if c.success]
    availability = len(passed)/len(checks)
    speed = sum(max(0, 1-c.response_ms/2000) for c in passed)/len(checks)
    return round(80*availability+20*speed)
