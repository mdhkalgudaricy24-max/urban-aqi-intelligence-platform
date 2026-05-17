# backend/app/core/cpcb_aqi.py

def get_sub_index(value: float, breakpoints: list) -> float | None:
    """Calculates sub-index based on CPCB linear interpolation formula."""
    if value is None or value < 0:
        return None
    for bp in breakpoints:
        if bp['min'] <= value <= bp['max']:
            return ((bp['ih'] - bp['il']) / (bp['max'] - bp['min'])) * (value - bp['min']) + bp['il']
    return None

def calculate_instantaneous_cpcb_aqi(pm25: float = None, pm10: float = None) -> float | None:
    """
    Proxy instantaneous CPCB AQI. 
    Uses 24hr breakpoints but applies them to 1hr readings for real-time dashboard responsiveness.
    """
    # Standard breakpoints for PM2.5
    bp_pm25 =[
        {'min': 0, 'max': 30, 'il': 0, 'ih': 50},
        {'min': 31, 'max': 60, 'il': 51, 'ih': 100},
        {'min': 61, 'max': 90, 'il': 101, 'ih': 200},
        {'min': 91, 'max': 120, 'il': 201, 'ih': 300},
        {'min': 121, 'max': 250, 'il': 301, 'ih': 400},
        {'min': 251, 'max': 9999, 'il': 401, 'ih': 500}
    ]
    
    # Standard breakpoints for PM10
    bp_pm10 =[
        {'min': 0, 'max': 50, 'il': 0, 'ih': 50},
        {'min': 51, 'max': 100, 'il': 51, 'ih': 100},
        {'min': 101, 'max': 250, 'il': 101, 'ih': 200},
        {'min': 251, 'max': 350, 'il': 201, 'ih': 300},
        {'min': 351, 'max': 430, 'il': 301, 'ih': 400},
        {'min': 431, 'max': 9999, 'il': 401, 'ih': 500}
    ]
    
    indices = [
        get_sub_index(pm25, bp_pm25),
        get_sub_index(pm10, bp_pm10),
    ]
    
    valid_indices = [idx for idx in indices if idx is not None]
    
    if not valid_indices:
        return None
        
    return round(max(valid_indices), 2)