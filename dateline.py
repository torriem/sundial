import math
import vector

CYLINDRICAL = 0
FLAT = 1

EPSILON = 0.00000001
def get_function(latitude, tip, gnomon_height=1, sundial_type = FLAT):
    """
        Returns a function to draw a date line at a particular
        relative sun angle, corrected for latitude, and for the
        tip of sundial surface.  Basically we keeping the
        surface aligned with the Z-axis plane, and rotating the
        solar "cone" relative to it, based on the latitude and
        tip.

        @type  latitude: number from -90 to 90
        @param latitude: latitude the chart is for

        @type  tip: tuple of two numbers, or None
        @param tip: If not None, this is the x and y tip to apply
                    to the sundial surface. For example, to make a sundial that
                    is facing up, but tipped to the west, tip=(0,15). If the
                    sundial is on the vertical fact of a building, facing 
                    SE, tip=(90,-45)

        @type  gnomon_height: number >0
        @param gnomon_height: height of gnomon perpendicular to the 
                              the sundial surface.
    """
    if gnomon_height <=0:
        raise ValueError("Gnonon has to be greater than zero units.")

    if sundial_type == CYLINDRICAL:
        # if it's a cylindrical sundial, then the date line is a 
        # straight line, with the y coordinate being a simple
        # function of tan.
        def cylindrical_sunangle_to_y(x, rel_sun_declination):
            return math.tan(math.radians(rel_sun_declination))*gnomon_height
        return cylindrical_sunangle_to_y

    # otherwise we are going to get a function that calculates the date
    # line parabola given the latitude, tip, and relative sun declination.
    # Since this involves a number of vector calculations that only need to
    # be made once per sundial, we calculate them all here now, make a
    # closure, and then return a custom curve function.

    # The curve is calculated by rotating a cone representing the sun's
    # max and min declinations (23.45 to -23.45) to account for latitude
    # and sundial tip angle (incline), and then intersecting that cone
    # with a plane (the ground).  The resulting equation is a curve
    # that represent the path that the gnomon's shadow would make as it
    # sweeps across the ground.

    if latitude > 90 or latitude < -90:
        raise ValueError("Latitude must be between -90.0 and 90 degrees.")

    # Calculate the sum rotation vector for the cone given the
    # latitude and tip (or incline) of the sundial.

    # Figure out the resulting cone rotation by rotating a unit vector
    # I'm not sure why this unit vector has to be in the X direction, but
    # this is the only way I could get all the tip[] transforms to apply
    # in a way that would give us curves consistent with the vector
    # calculations used in the Sundial class.
    v = (1,0,0)

    # We start by assuming we're at the equator
    v = vector.rotate(v,90-latitude,vector.ROTATE_Z)

    if not tip:
        tip = (0,0)
    
    # Now we add in the incline or tip of the sundial to the
    # unit vector (in both X and Y dimensions)
    
    if len(tip)>2:
        v = vector.rotate(v, tip[2], vector.ROTATE_X) #Z is really X.??

    v = vector.rotate(v, tip[1], vector.ROTATE_Y) #Y
    v = vector.rotate(v, tip[0], vector.ROTATE_Z) #Z is really X in terms of tip?


    if abs(v[0]) < EPSILON and abs(v[1]) < EPSILON:
        # chart should not be rotated at all; equator
        rotx = 90
    elif abs(v[1]) < EPSILON:
        # special case, chart is actually vertical
        rotx = 180
    else:
        rotx = 90-math.atan(v[0]/v[1]) * 180 / math.pi

    if abs(1-v[2]) < EPSILON:
        roty = 0
    else:
        roty = 90-math.acos(v[2]) * 180 / math.pi

    #print v
    #print (rotx, roty)

    # Now we rotate the formula of the cone, and intersect
    # it with a plane (z=0).  The resulting formula is a curve
    # function, which we then return for use by the sundial 
    # generator.

    # TODO, probably use an epsilon value and zero out
    # any terms that are close to zero to make the math
    # faster below.

    cos_roty = math.cos(math.radians(roty))
    sin_roty = math.sin(math.radians(roty))
    cos_roty2 = cos_roty * cos_roty
    sin_roty2 = sin_roty * sin_roty

    cos_rotx = math.cos(math.radians(rotx))
    sin_rotx = math.sin(math.radians(rotx))
    cos_rotx2 = cos_rotx * cos_rotx
    sin_rotx2 = sin_rotx * sin_rotx

    #TODO: precompute all the non-sun trig parts
    #      factor out x^2 and z^2 as adding is
    #      faster than multiplying

    #cos_roty_sin_roty = cos_roty * sin_roty

    #sin_rotx * cos_roty * sin_roty
    #cos_rotx * sin_rotx * cos_roty2
    #cos_rotx2 * cos_roty2
    #cos_rotx * cos_roty * sin_roty
    #cos_roty2 + cos_rotx2 * cos_roty2

    z = -gnomon_height

    def dateline_formula (x, rel_sun_declination):
        sunangle = 90 - abs(rel_sun_declination)

        cos_sun = math.cos(math.radians(sunangle))
        cos_sun2 = cos_sun * cos_sun

        if rel_sun_declination > 0:
            sign = -1
        else:
            sign = 1

        try:
            """
            # unoptimized, raw algebra

            y = ( x * sin_rotx * cos_roty * sin_roty - z*cos_rotx * sin_rotx * cos_roty2 + \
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
            """
            # somewhat optimized to reduce multiplication
            y = ( x * sin_rotx * cos_roty * sin_roty - z*cos_rotx * sin_rotx * cos_roty2 + \
                  + sign * math.sqrt \
                    (
                      x**2 * (cos_sun2 - 
                              cos_rotx2 * cos_roty2 * cos_sun2 - 
                              cos_sun2 * cos_sun2) -\
                      x * z * 2 * cos_rotx * cos_roty * sin_roty * cos_sun2 - \
                      z**2 * cos_sun2 * (cos_sun2 - cos_roty2) \
                    ) 
                  )\
                / \
                  (
                    cos_sun2 - cos_roty2 + cos_rotx2 * cos_roty2
                  )
        except ValueError:
            # x is outside the limits of this equation. Not sure quite how to
            # best indicate this.
            return None

        return y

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


    dateline_func = get_function(40.13,15,304.8)
    latitude = 49.87
    diameter = 304.8
    tip = (0,15)


    print dateline_func(0,23.45)
    print _sh_flat(0,23.45)
    print dateline_func(0,-23.45)
    print _sh_flat(0,-23.45)
    print '-----'
    print dateline_func(0,0)
    print _sh_flat(0,0)


    print '-----'
    print dateline_func(100,23.45)
    print dateline_func(100,-23.45)
    

