#!/usr/bin/python2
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
import dateline
import linesegment

import math
import datetime

WINTER_SPRING=0
SUMMER_FALL=1
WINTER = 0
SPRING = 0
SUMMER = 1
FALL = 1

CYLINDRICAL=0
FLAT=1

NORMAL=0
PRECISION_FULL_YEAR=1
PRECISION_HALF_YEAR=2

days= { SUMMER_FALL: (174, 358),
        WINTER_SPRING: (-9, 174), }

class Sundial(object):

    """
        Class to calculate the lines of a sundial.  Instead of
        drawing or setting the scale, it bases all calculations
        on a specified gnomon height from the surface of the sundial, 
        which defaults to 1 if not specified.
    """
    
    # Equation of time table to calculate time offset and sun declination
    eot_table = analemma.EOTTable()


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
            @return: tuple of x,y coordinates of shadow tip on surface
                     of sundial, if the shadow intersects the surface.
                     If no intersection, returns None.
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
        if self.type_ == FLAT:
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
            shadow = vector.rotate(shadow, self.latitude, vector.ROTATE_X)
            #print ("after:" ,shadow)

            if self.tip:
                # rotate about the x axis if the sundial is to be tipped in the
                # x axis (say for vertical display)
                shadow = vector.rotate(shadow, -self.tip[0],vector.ROTATE_X)
                # rotate about the y axis if the chart surface is tipped in the
                # y axis direction, say for an east-facing chart
                shadow = vector.rotate(shadow, -self.tip[1],vector.ROTATE_Y)

            # if the z axis of the vector now points away from the surface,
            # it does not intersect.
            if not shadow[2] > 0: 
                return None # no intersection with chart

            factor = self.gnomon_height / shadow[2] # scale shadow until it touches the ground (z axis = 0)
            shadow = shadow * factor

            return (shadow[0], shadow[1])

        else: # assume cylindrical
            if rel_solar_hour < -6 or rel_solar_hour > 6:
                return None

            return (self.gnomon_height * rel_solar_hour * math.pi / 24, 
                    self.gnomon_height * math.tan(math.radians(sun_dec))/2)

    def set_dateline_function(self):
        #TODO make type_ a slot and make this automatic
        self.dateline = dateline.get_function(self.latitude, self.tip, sundial_type=self.type_)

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
        lines = []
        points = []

        adjust, sun_angle = self.eot_table[date]

        if self.type_ == CYLINDRICAL:
            return [ [ (startx, self.dateline(startx, sun_angle)),
                       (endx,   self.dateline(endx, sun_angle)) ] ]

        for x in xrange(startx, int(endx), step):
            y = self.dateline(x, sun_angle)
            if y == None: # Is this right to append (x,0)?
                points.append((x,0)) 
                points and lines.append(points)
                points = []
            else:
                points.append( (x,y) )

        points and lines.append(points)

        return lines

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
            if self.type_ == CYLINDER:
                return [ [ self.sundec_hour_to_xy(-analemma.MAX_SUN_DEC, hour),
                           self.sundec_hour_to_xy( analemma.MAX_SUN_DEC, hour) ] ]
            else:
                return self.hour_line_for_days(hour,1,366,step)
        else:
            return self.hour_line_for_days( 
                            hour, 
                            days[self.precision_season][0],
                            days[self.precision_season][1],
                            step)

    def analemmatic_hour_angle(self, hour):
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

        angle = math.atan(math.tan(hour * math.pi / 12) / \
                          math.sin(self.latitude * math.pi / 180) ) * \
                180 / math.pi

        if hour > 6:
            angle += 180

        if hour > 18:
            angle += 180

        if hour < -6:
            angle -= 180

        if hour <= -18:
            angle -= 180

        return angle

    def analemmatic_gnomon_position(self, ellipse_width, day):
        """
            Calculates the distance the gnomon needs to move on
            the N/S axis of the ellipse, from center, for a given
            day.
        """

        sundec = self.eot_table[day][1]

        return ellipse_width/2 * math.cos(self.latitude * math.pi / 180) \
                               * math.tan(sundec * math.pi / 180)




    def __init__(self, *args, **kwargs):
        """
            

        """
        self.dateline_resolution = 10 # minutes per line segment
        self.hourline_resolution = 4 # days per hour line
        self.latitude = kwargs.get('latitude',0)

        # Caller takes care of adjustments like this
        ##self.longitude = kwargs.get('longitude',0)
        ##self.timezone = kwargs.get('timezone',0)

        self.type_ = kwargs.get('type',FLAT)
        self.precision_type = kwargs.get('precision_type',NORMAL)
        self.precision_season = kwargs.get('precision_season',SUMMER_FALL)
        
        self.tip = kwargs.get('tip',None)
        # if it's cylindrical,then tip is ignored


        self.gnomon_height = kwargs.get('gnomon_height',1)

        self.set_dateline_function()
        
        # before doing real work, internal variables like the adjustment
        # need to be calculated.  

if __name__ == "__main__":
    mydial = Sundial(latitude=49.71, type=FLAT)
    print (dir(mydial))

    for x in xrange(-24,25):
        print (mydial.analemmatic_hour_angle(x))
        

