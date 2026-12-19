"""Editorial recommendation and hard production budget are independent."""
import math
from decimal import Decimal

RECOMMENDED_SECONDS=60
MAX_SECONDS=300

def duration(shots):
    lengths=[s.get('duration') for s in shots]
    if not lengths or any(isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x) or x<=0 for x in lengths):
        raise ValueError('Each shot must have a positive, finite duration')
    total=sum(Decimal(str(x)) for x in lengths)
    if total>MAX_SECONDS:raise ValueError('PyReels video duration exceeds 300 seconds (5 min)')
    return float(total)
