import math

def get_function(rotx, roty, distance):
    """
        Returns a function that calculates the hyperbola
        of the solar cone rotated to the x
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

    sin_roty = math.sin(math.radians(roty))
    cos_roty = math.cos(math.radians(roty))
    sin_roty2 = sin_roty * sin_roty
    cos_roty2 = cos_roty * cos_roty

    sin_rotx = math.sin(math.radians(rotx))
    cos_rotx = math.cos(math.radians(rotx))
    sin_rotx2 = sin_rotx * sin_rotx
    cos_rotx2 = cos_rotx * cos_rotx

    sin_2rotx = math.sin(math.radians(rotx)*2)

    z = -distance


    def dateline_formula (x, rel_sun_declination):
        sunangle = 90 - abs(rel_sun_declination)

        sin_sun = math.sin(math.radians(sunangle))
        cos_sun = math.cos(math.radians(sunangle))

        sin_sun2 = sin_sun * sin_sun
        cos_sun2 = cos_sun * cos_sun

        if rel_sun_declination > 0:
            sign = -1
        else:
            sign = 1

        try:
            y = ( x * cos_roty * sin_roty * sin_rotx - z*cos_rotx * sin_rotx * cos_roty2 + \
                  + sign * math.sqrt \
                    (
                      x**2 * cos_sun2 - \
                      x**2 * cos_rotx2 * cos_roty2 * cos_sun2 - \
                      x**2 * cos_sun2 * cos_sun2 - \
                      x * z * 2 * cos_rotx * cos_roty * sin_roty * cos_sun2 - \
                      z**2 * cos_sun2 * cos_sun2 + \
                      z**2 * cos_roty2 * cos_sun2
                    ) 
                  )\
                / \
                  (
                    cos_sun2 - cos_roty2 + cos_rotx2 * cos_roty2
                  )

        except ValueError:
            return None
                
        
        # also TODO: Break equation down and detect if x is outside the
        # definition of the shape (circle or elipse).

        return y # invert for my coordinate system

    return dateline_formula

if __name__ == '__main__':
    import vector

    latitude = 0
    diameter = 1


    def _sh_flat (x,y):
        # first create vector angled from the sun straight overhead at 
        # declination specified by y, as if we were at the equator
        shadow = vector.rotate([0,0,-1], y, vector.ROTATE_X )

        # rotate the vector about the y axis, 15 degrees for each hour, where
        # hour 0 is straight overhead (solar noon). No adjustments for longitude
        # or equation of time are made
        shadow = vector.rotate(shadow, x/24.0*360-180, vector.ROTATE_Y)

        # Finally rotate it according to latitude
        #print ("before: ",shadow)
        shadow = vector.rotate(shadow, latitude, vector.ROTATE_X)
        #print ("after:" ,shadow)

        if tip:
            # rotate about the x axis if the sundial is to be tipped in the
            # x axis (say for vertical display)
            shadow = vector.rotate(shadow, -tip[0],vector.ROTATE_X)
            # rotate about the y axis if the chart surface is tipped in the
            # y axis direction, say for an east-facing chart
            shadow = vector.rotate(shadow, -tip[1],vector.ROTATE_Y)

        # How can we tell if the vector actually hits the plane.
        if not shadow[2] > 0: 
            return None # no intersection with chart

        factor = diameter / shadow[2] # scale shadow until it touches the ground (z axis = 0)
        shadow = shadow * factor
        #return ( -s[0], -s[1] ) # Make S up, or ground up
        return ( shadow[0],shadow[1] ) # Make N up, or Sky up.


    dateline_func = get_function(49.87,15,304.8)
    latitude = 49.87 
    diameter = 304.8
    tip = (0,15)


    print dateline_func(0,23.45)
    print _sh_flat(0,23.45)
    print dateline_func(0,-23.45)
    print _sh_flat(0,-23.45)


    print '-----'
    print dateline_func(100,23.45)
    print dateline_func(100,-23.45)
    

