import math

def get_function(latitude, tilt, distance):
    """
        Returns a function that calculates the hyperbola
        of the solar cone rotated to 90-latitude on the x
        axis, and tilt degrees on the 7 axis, with the 
        z intercept distance units above the plane.  This
        will be an hyperbola, ellipse, or circle, depending
        on the latitude.

        By generating a function we avoid recalculating 
        the sines and cosines for every call.
    """

    # TODO, probably use an epsilon value and zero out
    # any terms that are close to zero to make the math
    # faster below.

    sin_tilt = math.sin(math.radians(tilt))
    cos_tilt = math.cos(math.radians(tilt))
    sin_tilt2 = sin_tilt * sin_tilt
    cos_tilt2 = cos_tilt * cos_tilt

    sin_lat = math.sin(math.radians(90-latitude))
    cos_lat = math.cos(math.radians(90-latitude))
    sin_lat2 = sin_lat * sin_lat
    cos_lat2 = cos_lat * cos_lat

    z = distance


    def dateline_formula (x, rel_sun_declination):
        sunangle = abs(rel_sun_declination)

        sin_sun = math.sin(math.radians(sunangle))
        cos_sun = math.cos(math.radians(sunangle))

        sin_sun2 = sin_sun * sin_sun
        cos_sun2 = cos_sun * cos_sun

        if rel_sun_declination < 0:
            sign = -1
        else:
            sign = 1

        term1 = x * cos_tilt * sin_sun2 * sin_lat*sin_tilt - \
                z * cos_lat * cos_sun2 * sin_lat

        term2 =  ( x**2 * -2 * sin_lat2 * sin_sun2 * sin_tilt2 - x**2 + \
                 x**2 * sin_lat2 + x**2 * sin_sun2 + x**2 * sin_tilt2 - \
                 2*x*z * cos_lat * cos_tilt * sin_lat2 * sin_sun2 * sin_tilt -\
                 2*x*z * cos_tilt * cos_lat2 * cos_lat * sin_sun2 * sin_tilt -\
                 z**2 * sin_sun2 * sin_tilt2 + z**2 * sin_sun2 \
               ) * cos_sun2

        term3 = ( -cos_tilt2*sin_lat2*sin_sun2 + cos_lat2*cos_sun2)

        print (term1, term2, term3)

        y = x * cos_tilt * sin_sun2 * sin_lat*sin_tilt - \
            z * cos_lat * cos_sun2 * sin_lat + \
            sign * math.sqrt ( 
               ( x**2 * -2 * sin_lat2 * sin_sun2 * sin_tilt2 - x**2 + \
                 x**2 * sin_lat2 + x**2 * sin_sun2 + x**2 * sin_tilt2 - \
                 2*x*z * cos_lat * cos_tilt * sin_lat2 * sin_sun2 * sin_tilt -\
                 2*x*z * cos_tilt * cos_lat2 * cos_lat * sin_sun2 * sin_tilt -\
                 z**2 * sin_sun2 * sin_tilt2 + z**2 * sin_sun2 \
               ) * cos_sun2) \
             / \
             ( -cos_tilt2*sin_lat2*sin_sun2 + cos_lat2*cos_sun2)

        # easier to optimize this factorization I think. large parts
        # can be computed and stored in this closure.
        # TODO: optimize this and switch to this
        y1 = x * cos_tilt * sin_sun2 * sin_lat*sin_tilt - \
             z * cos_lat * cos_sun2 * sin_lat + \
             sign * math.sqrt ( 
               ( x**2 * (-2 * sin_lat2 * sin_sun2 * sin_tilt2 - 1 + \
                 sin_lat2 + sin_sun2 + sin_tilt2) - \
                 x*z * (2 * cos_lat * cos_tilt * sin_lat2 * sin_sun2 * sin_tilt +\
                        2 * cos_tilt * cos_lat2 * cos_lat * sin_sun2 * sin_tilt) -\
                 z**2 * (sin_sun2 * sin_tilt2 - sin_sun2 ) \
               ) * cos_sun2) \
             / \
             ( -cos_tilt2*sin_lat2*sin_sun2 + cos_lat2*cos_sun2)

        return y

    return dateline_formula

if __name__ == '__main__':
    dateline_func = get_function(00,0,304.8)


    print dateline_func(0,23.45)
    print dateline_func(0,-23.45)
    print dateline_func(-10,23.45)
    print dateline_func(-10,-23.45)
    
    print dateline_func(-10,0)
    print dateline_func(0,0)
    print dateline_func(10,0)


