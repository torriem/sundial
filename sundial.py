#!/usr/bin/python
from __future__ import print_function

"""
    Sundial calculator

    Copyright 2014 Michael Torrie <torriem@gmail.com>
    All rights reserved.
    Code licensed under the GPLv3.
    http://gplv3.fsf.org/
"""

""" This file is an attempt to make an class that generates sundial line segments.
    It's intended to be used to calculate the various date and hour lines for a 
    sundial for a specific latitude and inclination (if flat projection) of
    the sundial.  Also can calculate lines for cylindrical sundail.

    Not yet working. See the sundialsvg.py for a working sundial program that makes
    svg files.
"""

# Python 3.3 compatibility
from six.moves import xrange

import analemma
import vector
import linesegment

import math
import datetime

WINTER_SPRING=0
SUMMER_FALL=1
WINTER = 0
SPRING = 0
SUMMER = 1
FALL = 1
FULL_YEAR = 2

NORMAL=0
PRECISION=1

SVG=1

days= { SUMMER_FALL: (174, 358),
        WINTER_SPRING: (-9, 174), 
        FULL_YEAR: (-9,358),
      }

EPSILON = 0.0001 #don't need much precision

eot_table = analemma.EOTTable()

class SundialError(Exception):
    pass

class AnalemmaticSundialError(SundialError):
    pass

class Base(object):
    """
    Base sundial class that contains the few attributes common
    to all types of sundials including latitude, the gnomon height,
    and the coordinate system to use.

    """

    def __init__(self, *args, **kwargs):
        """
        kwarg gnomon_height: The height of the gnomon's tip, or axis
                             depending on what kind of sundial it is,
                             above the surface of the sundial.
        type  gnomon_height: number

        kwarg latitude: Latitude the sundial is intended to be placed at,
                        between -90 and 90 degrees
        type  latitude: number

        kwarg coord: Coordinate system to use, either NORMAL (0) or SVG(1).
                     Normal is -x,y to x,-y (conventional coordinate space),
                     SVG is -x,-y to x,y, used by SVG and screen coordinates.
        type  coord: NORMAL, SVG, 0, or 1

        """
        self.gnomon_height = kwargs.get('gnomon_height',1)

        if not self.gnomon_height > 0:
            raise SundialError("Gnomon height above the dial must be greater than zero.")

        self.latitude = kwargs.get('latitude',0)
        if self.latitude > 90 or self.latitude < -90:
            raise SundialError("Latitude must be between -90 and 90 degrees.")

        # Are we using a normal or SVG coordinate system?
        if kwargs.get('coord',NORMAL) == SVG:
            # Y is positive in the down direction
            self.y_flip = 1
        else:
            # Y is negative in the down direction (normal coordinates)
            self.y_flip = -1


class CylindricalSundial(Base):
    """
    Class to calculate the lines of a cylindrical sundial.  The
    markings should wrap around the inner surface of the cylinder.

    Instead of drawing or setting the scale, it bases all calculations
    on a specified gnomon height from the surface of the sundial, 
    which defaults to 1 if not specified.

    """
    def date_hour_to_xy(self, day_number, rel_solar_hour):
        """
            Based on the day number, and the solar time, where the time
            is relative to solar noon, being 0.  For example, solar 7am
            is -5, 4pm is 4.

            @type  day_number: integer
            @param day_number: day number from 1 to 366

            @type  rel_solar_hour: float
            @param rel_solar_hour: time in hours, relative to solar noon
                                   which is 0.  ex: 1.25 is 1:15pm

            @rtype : tuple or None
            @return: tuple of x,y coordinates of shadow cast be the end of the
                     gnomon on the on surface, relative to the surface.  If
                     the shadow does not touch the surface, returns None
        """
        (x,sundec) = eot_table[day_number]
        return self.sundec_hour_to_xy(sundec,rel_solar_hour + x/60.0)

    def sundec_hour_to_xy(self, sun_dec, rel_solar_hour):
        """
            Based on the relative solar declination and the solar time, 
            where the time is relative to solar noon, being 0.  For 
            example, solar 7am is -5, 4pm is 4.

            @type  sun_dec: float
            @param day_number: sun relative declination between -23.45 and 
                               23.45 about

            @type  rel_solar_hour: float
            @param rel_solar_hour: time in hours, relative to solar noon
                                   which is 0.  ex: 1.25 is 1:15pm

            @rtype : tuple or None
            @return: tuple of x,y coordinates of shadow tip on surface
                     of sundial, if the shadow intersects the surface.
                     If no intersection, returns None.
        """
        if rel_solar_hour < -6 or rel_solar_hour > 6:
            return None

        return (self.gnomon_height * rel_solar_hour * math.pi / 24, 
                self.y_flip * self.gnomon_height * math.tan(math.radians(sun_dec))/2)

    def dateline(self, x, relative_sundec):
        return math.tan(math.radians(relative_sundec))*self.gnomon_height

    def sundec_line(self, sundec, startx, endx, step):
        """
            Generate a list of line segments that represent a curve at
            a specific sun declination, from startx to endx (actual 
            drawing coordinates).  In a flat projection, this curve will 
            be either a parabola, hyperbola, or circle, depending on 
            latitude. In a cylindrical sundial, this line will simply be
            a straight line from startx to endx at the y coordinate
            returned from a TAN on the sun's declination angle.

        """

        return [ [ (startx, self.dateline(startx, sundec)),
                   (endx,   self.dateline(endx, sundec)) ] ]

    def day_line(self, day, startx, endx, step):
        """
            Generate a list of line segments that represent a day
            curve from startx to endx (actual drawing coordinates).
            In a flat projection, this curve will be either a 
            parabola, hyperbola, or circle, depending on latitude.
            In a cylindrical sundial, this line will simply be
            a straight line from startx to endx at the y coordinate
            returned from a TAN on the sun's declination angle.

        """
        return sundec_line( eot_table[day][1], startx, endx, step )

    def hour_line_for_days(self, hour, start_day, end_day, step):
        """
            Generate a list of line segments marking the hour line
            on the chart, but only between the days specified. 
            The sun's relative declination will be looked up from
            those days.  If a precision sundial is requested, then
            these line segments will form part of the analemma
            figure.
        """

        # Calculate the hour lines, adjusted for the equation of time
        # if precision chart requested

        lines = []
        points = []

        if self.precision_type == NORMAL:
            eot = False
        else:
            eot = True

        for d in xrange(start_day, end_day, step):
            if d == 0: continue # not sure if this is correct, but 0 overlaps with 366
            # look up mean time adjustments (x), and also sun relative declination (y)
            (x,sundec) = eot_table[d]

            if not eot: x = 0

            x = hour + x/60.0 #adjust for equation of time, if desired
            point = self.sundec_hour_to_xy(sundec, x)
            
            if not point: 
                points and lines.append(points)
                points = []
            else:
                points.append( point )

        points and lines.append(points)

        return lines

    def hour_line(self, hour, step):
        """
            Generate a list of line segments corresponding to the
            hour line specified.  If precision sundial is wanted,
            only the desired season will be drawn (half of the
            analemma).  May be more than one line segment returned.

        """
        if self.precision_type == NORMAL:
            return [ [ self.sundec_hour_to_xy(-analemma.MAX_SUN_DEC, hour),
                       self.sundec_hour_to_xy( analemma.MAX_SUN_DEC, hour) ] ]
        else:
            return self.hour_line_for_days( 
                            hour, 
                            days[self.precision_season][0],
                            days[self.precision_season][1],
                            step)

    def gnomon_intersect (self):
        """
            calculate the coordinates of the end of the shadow-casting
            gnomon where it intersects the plane of the sundial, when
            pointing at celestial north pole.  The coordinates are
            relative to (0,0) which are the coordinates of the tip of the
            gnomon in the air, self.gnomon_height above the chart, all
            relative to the chart itself.

            TODO: How to indicate the gnomon is "off the page" as it were?
                  And calculate the angle of the gnomon and how it should
                  be placed relative to the chart.
        """

        return None  # this doesn't make sense in this context, as the gnomon
                     # is along the axis of the cylinder, and must point at
                     # celestial north.

    def center_hour(self):
        """
            Calculate the solar hour when when the shadow ray is completely
            perpendicular to the chart's surface.  In other words when the sun
            is directly over the surface.  For a flat surface on the ground, 
            this will always be 0 (solar noon).
        """
        return 0
        # TODO allow cylindrical projects to be rotated about gnomon
 
    def hour_angle (self, hour):
        """
            Returns the uncorrected shadow angle from the point on the chart
            where the gnomon intersects the chart, where 0 degrees is the top
            of the chart, and angle is measured like a compass.
            
            For cylindrical sundials we'll just return 15 degrees * angle.

            Returns None if the chart is parallel to the gnomon (equator, for
            example).
        """

        # TODO account for any rotation when we allow that
        return hour * 15

    def __init__(self, *args, **kwargs):
        """
        @type  rot: tuple of three numbers
        @kwarg rot: translation in three axis, one at a time in
                    degrees, first in X, then Y, then Z

        @type  precision_type: one of NORMAL or PRECISION or 0 or 1
        @kwarg precision_type: indicate whether chart includes equation
                               of time adjustments in the markings

        @type  precision_season: one of WINTER, SPRING, WINTER_SPRING,
                                 SUMMER, FALL, SUMMER_FALL, FULL_YEAR,
                                 0, 1 or 2
        @kwarg precision_season: indicates which season to generate the
                                 eot-corrected hour lines for.
       
        See sundial Base constructor for more kwargs
        """
        super(CylindricalSundial,self).__init__(*args, **kwargs)
        self.rot = kwargs.get('rot',None)
        self.precision_type = kwargs.get('precision_type',NORMAL)
        self.precision_season = kwargs.get('precision_season',SUMMER_FALL)
        self.rot = kwargs.get('rot',None) #only allow rotation along the
                                          #gnomon axis.


class FlatSundial(Base):

    """
    Class to calculate the lines of a flat sundial.  Instead of
    drawing or setting the scale, it bases all calculations
    on a specified gnomon height from the surface of the sundial, 
    which defaults to 1 if not specified.
    """
    
    @property
    def latitude(self):
        return self._latitude

    @latitude.setter
    def latitude(self, new_latitude):
        self._latitude = new_latitude
        if not hasattr(self,"_rot"): return

        # if we already have latitude and rot set, go ahead and
        # regenerate the dateline function
        self._set_dateline_function()

    @property
    def rot(self):
        return self._rot

    @rot.setter
    def rot(self, new_rotation):
        self._rot = new_rotation
        if not hasattr(self,"_latitude"): return

        # if we already have latitude and rot set, go ahead and
        # regenerate the dateline function
        self._set_dateline_function()
 
    def date_hour_to_xy(self, day_number, rel_solar_hour):
        """
        Based on the day number, and the solar time, where the time
        is relative to solar noon, being 0.  For example, solar 7am
        is -5, 4pm is 4.

        @type  day_number: integer
        @param day_number: day number from 1 to 366

        @type  rel_solar_hour: float
        @param rel_solar_hour: time in hours, relative to solar noon
                               which is 0.  ex: 1.25 is 1:15pm

        @rtype : tuple or None
        @return: tuple of x,y coordinates of shadow cast be the end of the
                 gnomon on the on surface, relative to the surface.  If
                 the shadow does not touch the surface, returns None
        """
        return sundec_hour_to_xy(sun_declination(day_number),rel_solar_hour)

    def sundec_hour_to_xy(self, sun_dec, rel_solar_hour):
        """
        Based on the relative solar declination and the solar time, 
        where the time is relative to solar noon, being 0.  For 
        example, solar 7am is -5, 4pm is 4.

        @type  sun_dec: float
        @param day_number: sun relative declination between -23.45 and 
                           23.45 about

        @type  rel_solar_hour: float
        @param rel_solar_hour: time in hours, relative to solar noon
                               which is 0.  ex: 1.25 is 1:15pm

        @rtype : tuple or None
        @return: tuple of x,y coordinates of shadow tip on surface
                 of sundial, if the shadow intersects the surface.
                 If no intersection, returns None.
        """
        # first create vector angled from the sun straight overhead at 
        # declination specified by y, as if we were at the equator
        shadow = vector.rotate([0,0,-1], sun_dec, vector.ROTATE_X )

        # rotate the vector about the y axis, 15 degrees for each hour, where
        # hour 0 is straight overhead (solar noon). No adjustments for longitude
        # or equation of time are made
        shadow = vector.rotate(shadow, rel_solar_hour/24.0*360-180, 
                               vector.ROTATE_Y)

        # Finally rotate it according to latitude
        #print ("before: ",shadow)
        shadow = vector.rotate(shadow, self._latitude, vector.ROTATE_X)
        #print ("after:" ,shadow)

        if self._rot:
            # since we are rotating the sun instead of the surface, we apply
            # the transformations one axis at a time, Z, Y ,X.  If we were 
            # rotating the surface we'd apply them X, Y, Z.  Otherwise the
            # result of the sun cone relative to the surface won't be the same.
            shadow = vector.rotate(shadow, -self._rot[2],vector.ROTATE_Z)
            shadow = vector.rotate(shadow, -self._rot[1],vector.ROTATE_Y)
            shadow = vector.rotate(shadow, -self._rot[0],vector.ROTATE_X)


        # if the z axis of the vector now points away from the surface,
        # it does not intersect.
        if not shadow[2] > 0: 
            return None # no intersection with chart

        factor = self.gnomon_height / shadow[2] # scale shadow until it touches the ground (z axis = 0)
        shadow = shadow * factor

        return (shadow[0], self.y_flip * shadow[1]) # shadow's Z should be zero.

    def _set_dateline_function(self):
        """
        Derive the curve function for a date line on this chart given
        the current latitude and chart orientation, and assign this
        curve function to self.dateline().  The reason we do this is because
        certain computations need to only be done once when the latitude 
        and chart orientation are set, and we can cache these results in
        a function closure. The reason for using a closure is to gain a tiny
        bit more speed, rather than have each number looked up as an attribute
        in the instance.
        """

        # Figure out the resulting cone rotation by rotating a unit vector
        # I'm not sure why this unit vector has to be in the X direction, but
        # this is the only way I could get all the tip[] transforms to apply
        # in a way that would give us curves consistent with the vector
        # calculations used in the Sundial class.
        v = (1,0,0)

        # We start by assuming we're at the equator
        v = vector.rotate(v,90-self._latitude,vector.ROTATE_Z)

        # Now we add in the incline or tip of the sundial to the
        # unit vector (in both X and Y dimensions)
    
        if self._rot:
            v = vector.rotate(v, self._rot[2], vector.ROTATE_X) #Z is really X.??
            v = vector.rotate(v, self._rot[1], vector.ROTATE_Y) #Y
            v = vector.rotate(v, self._rot[0], vector.ROTATE_Z) #Z is really X in terms of tip?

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

        z = -self.gnomon_height

        # make this a closure for speed, rather than use attributes to store
        # the above calculations and then call this as a normal method.
        def dateline_formula (x, rel_sun_declination):
            """
            Returns the y coordinate given an x value and a relative
            sun declination angle.  If plotted along x axis, thus function
            forms a curve, either an ellipse, parabola, or hyperbola,
            depending on the chart's latitude and orientation.

            @param x: x coordanate
            @type  x: number

            @param rel_sun_declination: Angle of sun's relative declination
                                        from -23.45 to 23.45 degrees.
            @type  rel_sun_declination: number

            @return: y coordinate on the curve at point x
            @rtype : floating point number

            """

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

        # set the method
        self.dateline = dateline_formula

    def sundec_line(self, sundec, startx, endx, step):
        """
        Generate a list of line segments that represent a curve at
        a specific sun declination, from startx to endx (actual 
        drawing coordinates).  In a flat projection, this curve will 
        be either a parabola, hyperbola, or circle, depending on 
        latitude. In a cylindrical sundial, this line will simply be
        a straight line from startx to endx at the y coordinate
        returned from a TAN on the sun's declination angle.

        """

        # TODO: bring line function stuff into this method, make cylindrical
        # sundials a different class
        lines = []
        points = []

        for x in xrange(startx, int(endx), step):
            y = self.dateline(x, sundec)
            if y == None: # Is this right to append (x,0)?
                points.append((x,0)) 
                points and lines.append(points)
                points = []
            else:
                points.append( (x, self.y_flip * y) )

        points and lines.append(points)

        return lines

    def day_line(self, day, startx, endx, step):
        """
        Generate a list of line segments that represent a day
        curve from startx to endx (actual drawing coordinates).
        In a flat projection, this curve will be either a 
        parabola, hyperbola, or circle, depending on latitude.
        In a cylindrical sundial, this line will simply be
        a straight line from startx to endx at the y coordinate
        returned from a TAN on the sun's declination angle.
        """
        return sundec_line( eot_table[day][1], startx, endx, step )

    def hour_line_for_days(self, hour, start_day, end_day, step):
        """
        Generate a list of line segments marking the hour line
        on the chart, but only between the days specified. 
        The sun's relative declination will be looked up from
        those days.  If a precision sundial is requested, then
        these line segments will form part of the analemma
        figure.
        """

        # Calculate the hour lines, adjusted for the equation of time
        # if precision chart requested

        lines = []
        points = []

        if self.precision_type == NORMAL:
            eot = False
        else:
            eot = True

        for d in xrange(start_day, end_day, step):
            if d == 0: continue # not sure if this is correct, but 0 overlaps with 366
            # look up mean time adjustments (x), and also sun relative declination (y)
            (x,sundec) = eot_table[d]

            if not eot: x = 0
            x = hour + x/60.0 #adjust for equation of time, if desired
            point = self.sundec_hour_to_xy(sundec, x)
            
            if not point: 
                points and lines.append(points)
                points = []
            else:
                points.append( point )

        points and lines.append(points)

        return lines

    def hour_line(self, hour, step):
        """
        Generate a list of line segments corresponding to the
        hour line specified.  If precision sundial is wanted,
        only the desired season will be drawn (half of the
        analemma).  May be more than one line segment returned.

        """
        if self.precision_type == NORMAL:
            # only need to do half the year
            return self.hour_line_for_days(hour,
                                           days[SPRING_SUMMER][0],
                                           days[SPRING_SUMMER][1],
                                           step)
        else:
            return self.hour_line_for_days( 
                            hour, 
                            days[self.precision_season][0],
                            days[self.precision_season][1],
                            step)

    def gnomon_intersect (self):
        """
        calculate the coordinates of the end of the shadow-casting
        gnomon where it intersects the plane of the sundial, when
        pointing at celestial north pole.  The coordinates are
        relative to (0,0) which are the coordinates of the tip of the
        gnomon in the air, self.gnomon_height above the chart, all
        relative to the chart itself.

        TODO: How to indicate the gnomon is "off the page" as it were?
              And calculate the angle of the gnomon and how it should
              be placed relative to the chart.
        """

        # edge cases:
        # no intersection (tipped, or at equator)
        # straight up (north or south pole, or tipped)

        # no error checking yet here at all, no checking of edge cases

        # start with a vertical gnomon, then rotate it to point at celestial
        # north pole

        if self._latitude < 0:
            lat = -90 - self._latitude
        else:
            lat = 90 - self._latitude

        gnomon = vector.rotate((0,0,-1), lat, vector.ROTATE_X )
        
        if self._rot:
            gnomon = vector.rotate(gnomon, -self._rot[2], vector.ROTATE_Z )
            gnomon = vector.rotate(gnomon, self._rot[1], vector.ROTATE_Y )
            gnomon = vector.rotate(gnomon, self._rot[0], vector.ROTATE_X )

        if abs(gnomon[2]) < EPSILON:
            # No intersection with the ground
            return None

        factor = self.gnomon_height / gnomon[2]
        gnomon = gnomon * factor
        return (-gnomon[0], self.y_flip * -gnomon[1])

    def center_hour(self):
        """
        Calculate the solar hour when when the shadow ray is completely
        perpendicular to the chart's surface.  In other words when the sun
        is directly over the surface.  For a flat surface on the ground, 
        this will always be 0 (solar noon).
        """
       
        # imagine a pole pointing straight up from a face.  Now rotate
        # the face in the direction it will be facing.  Now we determine
        # the angle of the X component (along the Y axis). This will be
        # the solar angle when the shadow is completely perpendicular to
        # the surface.  In other words, the center of the chart.

        temp = vector.rotate( (0,0,1), self._rot[0], vector.ROTATE_X)
        temp = vector.rotate( temp, self._rot[1], vector.ROTATE_Y)
        temp = vector.rotate( temp, self._rot[2], vector.ROTATE_Z)

        # calculate angle of the X component (along the Y axis)
        # TODO: test this center hour function better. It's not quite
        # right. Probably need to use atan2
        if temp[1] < 0: sign= -1
        else: sign = 1

        print ("center hour", temp)

        return math.degrees(math.asin(temp[0])) / 15 #15 degres/hour
    
    def hour_angle (self, hour):
        """
        Returns the uncorrected shadow angle from the point on the chart
        where the gnomon intersects the chart, where 0 degrees is the top
        of the chart, and angle is measured like a compass.
        
        For cylindrical sundials we'll just return 15 degrees * angle.

        Returns None if the chart is parallel to the gnomon (equator, for
        example).
        """

        if not self.gnomon_intersect():
            # shadow angles don't make sense in this case, at least in
            # terms of a rotational angle.
            return None

        v = (1,0,0) # start vector selected by trial and error... It didn't
                    # give me the expected results when I used 0,1,0. Dunno
                    # why not. Maybe my vector rotating math is all off.  Or
                    # maybe my frames of reference aren't right.  But the
                    # result is right so I won't mess with it.

        # hour vector at the north pole where things are circular
        v = vector.rotate(v, hour*15, vector.ROTATE_Z)

        # rotate to what it will look like at our latitude
        v = vector.rotate(v, -90+self._latitude, vector.ROTATE_X)

        # now rotate the chart to it's desired orientation
        v = vector.rotate(v, -self._rot[2], vector.ROTATE_Z)
        v = vector.rotate(v, -self._rot[1], vector.ROTATE_Y)
        v = vector.rotate(v, -self._rot[0], vector.ROTATE_X)

        angle = 90-math.degrees(math.atan2(v[0],v[1]))
        if angle < 0: angle += 360

        return angle

    def __init__(self, *args, **kwargs):
        """
        @type  rot: tuple of three numbers
        @kwarg rot: translation in three axis, one at a time in
                    degrees, first in X, then Y, then Z

        @type  precision_type: one of NORMAL or PRECISION or 0 or 1
        @kwarg precision_type: indicate whether chart includes equation
                               of time adjustments in the markings

        @type  precision_season: one of WINTER, SPRING, WINTER_SPRING,
                                 SUMMER, FALL, SUMMER_FALL, FULL_YEAR,
                                 0, 1 or 2
        @kwarg precision_season: indicates which season to generate the
                                 eot-corrected hour lines for.
       
        See sundial Base constructor for more kwargs

        """

        super(FlatSundial,self).__init__(*args, **kwargs)
        
        self.rot = kwargs.get('rot',(0,0,0))
        self.precision_type = kwargs.get('precision_type',NORMAL)
        self.precision_season = kwargs.get('precision_season',SUMMER_FALL)

        

# Should this really be a subclass or should it just be part of the
# Sundial class?
class AnalemmaticSundial(Base):

    def hour_angle(self, hour):
        """
            Calculate the shadow angle for a flat, analemmatic
            sundial with a vertical, movable gnomon.  Hour
            markers should be arranged on an ellipse.  The gnomon
            must be adjusted for the time of year, and its position
            relative to the center of the ellipse can be calculated
            by the anallematic_gnomon_position() method of this
            class.  The resulting time must be adjusted manually
            by the equation of time.

            The ellipse's width to height ratio is equal to the sine
            of the latitude. TODO: southern latitude?

            Always assumes a flat sundial, and no tip or incline
        """

        if abs(self.latitude) < 0.0001:
            # cannot create a horizontal analemmatic sundial at the
            # equator.
            raise AnalemmaticSundialError("An analemmatic sundial cannot be \
created at the equator! Sundial latitude must be something other than zero.")


        angle = math.degrees(math.atan(math.tan(hour * math.pi / 12) / \
                          math.sin(math.radians(self.latitude) ) ))

        if hour > 6:
            angle += 180

        if hour > 18:
            angle += 180

        if hour < -6:
            angle -= 180

        if hour <= -18:
            angle -= 180

        if angle < 0:
            angle += 360

        if angle > 359:
            angle = angle % 360

        return angle

    def gnomon_position(self, day):
        """
            Calculates the distance the gnomon needs to move on
            the N/S axis of the ellipse, from center, for a given
            day.
        """

        sundec = eot_table[day][1]

        return self.width/2 * math.cos(self.latitude * math.pi / 180) \
                               * math.tan(sundec * math.pi / 180)
    
    def get_height(self):
        """
            Calculate the height of the analemma sundial elipse, given
            a width.  The height is equal to the width * sin(latitude).
        """

        # ratio of height to width is sine of latitude
        return math.sin(abs(self.latitude) * math.pi / 180) * self.width

    def focii(self):
        """
            Calculate the offset of the two focii of the sundial
            ellipse, along the east/west axis, from the center,
            given the width.  Offset is +/-.
        """
        return math.sqrt((self.width/2) **2 - (self.get_height()/2) **2)

    def string_length(self):
        """
            Calculate the length of string needed to draw an ellipse
            around the focii using the loop of string method.
        """

        # Pythagorean theorom to calculate distance from both focii to
        # top dead center of the ellipse, and then add in the distance
        # between the focii and that's about the length of string you 
        # need.
        return math.sqrt((self.get_height()/2) **2 + self.focii() **2) * 2 + \
               self.focii() * 2


    def __init__ (self, *args, **kwargs):
        super(AnalemmaticSundial,self).__init__(*args, **kwargs)

        # requested width of the sundial ellipse
        self.width = kwargs.get('width',1)




if __name__ == "__main__":

    FLAT=1
    # some testing.
    mydial1 = AnalemmaticSundial(latitude=49.71, type=FLAT, width=100)
    mydial2 = AnalemmaticSundial(latitude=-49.71, type=FLAT)
    mydial3 = AnalemmaticSundial(latitude=0.1, type=FLAT)

    for x in xrange(25):
        print (mydial1.hour_angle(x), mydial2.hour_angle(x), 
               mydial3.hour_angle(x))
        
    print ()

    print (mydial1.get_height())
    print (mydial1.focii())
    print (mydial1.string_length())

    print ()

    mydial1 = Sundial(latitude = 40, rot = [15,-15],type = FLAT)
    print ( mydial1.gnomon_intersect() )

    mydial1 = Test(latitude = 40, rot = [15,-15],type = FLAT)


