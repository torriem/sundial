"""
    Analemma calculation formulas

    Copyright 2014 Michael Torrie <torriem@gmail.com>
    All rights reserved.
    Code licensed under the GPLv3. That's right.  The GPLv3.
    http://gplv3.fsf.org/

    The formulas themselves are not copyrightable.
"""

from __future__ import print_function
import math

AVE_RADIAL_VEL = 0.98565327 #degrees per day of earth's travel around sun
MIN_PER_DEGREE = 3.98891967 #minutes per degree of earth's rotation
V = 78.746118 # value of v on March 21

MAX_SUN_DEC = 23.45 # maximum declination of the earth's tilt.

SINE_TILT   = math.sin(math.radians(MAX_SUN_DEC))
COSINE_TILT = math.cos(math.radians(MAX_SUN_DEC))

eot_cache = {}
sun_dec_cache = {}

# Class to build a cache of eot and sun declination values to
# avoid having to recompute all the time.  Pretends to be a
# dictionary.

class EOTTable(object):
    def __init__(self):
        self.eot_table = {}

    def __getitem__(self, key):
        key = int(key) # key should be from about -10 to 377

        if key in self.eot_table:
            return self.eot_table[key]

        eot = equation_of_time(key)
        dec = sun_declination(key)

        self.eot_table[key] = (eot,dec)
        return (eot,dec)

eot_table = EOTTable()

def equation_of_time(day_of_year):
    """
        Returns the time adjustment from solar time to local clock time
        in minutes, based on the day of the year (integer). This ranges
        from -15 to a bit over 15 minutes of correction

        @type  day_of_year: integer
        @param day_of_year: the day number of the year between -366 and 366
                            --if it's negative we wrap it around

        @rtype : float
        @return: adjustment in minutes between solar time and mean time
                 for specified day of the year
    """
    day_of_year = int(day_of_year)

    if day_of_year in eot_cache:
        return eot_cache[day_of_year]

    eot_ecc = (((AVE_RADIAL_VEL*(day_of_year-2))-((AVE_RADIAL_VEL*(day_of_year-2))+360/math.pi*0.016713*math.sin(math.radians(AVE_RADIAL_VEL*(day_of_year-2))))))*MIN_PER_DEGREE

    e = AVE_RADIAL_VEL * (day_of_year-80)
    if e >= 270:
        e -= 360
    elif e >= 90:
        e -= 180

    eot_tilt = MIN_PER_DEGREE * ( e- (math.degrees(math.atan(COSINE_TILT*math.tan(math.radians(e))))))

    # Combine the effect of the tilt with the effect of the eliptical orbit
    # The result is the offset in minutes.
    eot = eot_tilt + eot_ecc

    #print day_of_year, eot_ecc, e, eot_tilt, eot

    eot_cache[day_of_year] = eot

    return eot

def sun_declination(day_of_year):
    """
        Calculates the sun's declination based on the day of the year
        (an integer).  The result is returned in degrees.

        For example, Dec 22, day 356, is -23.45 degrees, and
        Jun 21, day 172, is 23.45 degrees.  
    """

    day_of_year = int(day_of_year)
    
    if day_of_year in sun_dec_cache:
        return sun_dec_cache[day_of_year]

    w = (((AVE_RADIAL_VEL*(day_of_year-2))+360/math.pi*0.016713*math.sin(math.radians(AVE_RADIAL_VEL*(day_of_year-2)))))-V

    sun_dec = math.degrees(math.asin(math.sin(math.radians(w)) * SINE_TILT))
    sun_dec_cache[day_of_year] = sun_dec

    return sun_dec

def sun_rise_set(day_of_year, latitude):
    #print (math.degrees(math.acos(-math.tan(math.radians(latitude)) * math.tan(math.radians(sun_declination(day_of_year))))))
    return math.degrees(math.acos(-math.tan(math.radians(latitude)) * math.tan(math.radians(sun_declination(day_of_year))))) / 15

    
if __name__ == '__main__':
    eot_table = EOT_Table()
    for x in range(1,367):
        # prime cache
        throwaway = eot_table[x]

    for x in range(1,367):
        print ('-----')
        print (x, equation_of_time(x), sun_declination(x))
        print (x, eot_table[x][0], eot_table[x][1])


    
