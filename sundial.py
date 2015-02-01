#!/usr/bin/python2

"""
    Cylindrical sundial chart generator

    Copyright 2014 Michael Torrie <torriem@gmail.com>
    All rights reserved.
    Code licensed under the GPLv3.
    http://gplv3.fsf.org/
"""

# Python 3.3 compatibility
from __future__ import print_function
from six.moves import xrange

import analemma
from analemma import equation_of_time, sun_declination, MAX_SUN_DEC, sun_rise_set
import vector
import dateline

try:
    import svgwrite
except ImportError:
    # if system copy isn't available, try using our local copy
    import sys
    import os
    sys.path.append(os.path.dirname(__file__) + '/local_packages')
    import svgwrite

from svgwrite import mm, inch

import math
import datetime
import numpy as np

WINTER_SPRING=0
SUMMER_FALL=1
WINTER = 0
SPRING = 0
SUMMER = 1
FALL = 1

CYLINDRICAL=0
INCLINED=1
FLAT=2

NORMAL=0
PRECISION_FULL_YEAR=1
PRECISION_HALF_YEAR=2

#TODO: Edge cases: equator,vertical east or west facing (chart should be verticle)
#                  north and south poles. Figure out how to center chart, size

class Sundial(object):

    """
        Class to calculate the lines of a sundial.  Instead of
        drawing or setting the scale, it bases all calculations
        on a gnomon height of 1 unit, or a distance of 1 unit
        from the surface of the sundial.

    """
    
    # Equation of time table to calculate time offset and sun declination
    eot_table = analemma.EOTTable()

    def __init__(self, *args, **kwargs):
        self.dateline_resolution = 10 # minutes per line segment
        self.hourline_resolution = 4 # days per hour line
        self.latitude = kwargs.get('latitude',0)
        self.longitude = kwargs.get('longitude',0)
        self.timezone = kwargs.get('timezone',0)
        self.type_ = kwargs.get('type',FLAT)
        self.precision_type = kwargs.get('precision_type',NORMAL)
        self.precision_season = kwargs.get('precision_season',SUMMER_FALL)
        self.tip = kwargs.get('tip',None)
        self.gnomon_height = kwargs.get('gnomon_height',1)

        self.chart_width = 0 # crop the chart to approximately this width
        self.chart_height = 0 # and this height
        self.chart_height_offset = 0 # TODO calculate the y center of the chart
        self.chart_radius = 0 # for round charts, radius squared

        self.dateline = None
        
        # before doing real work, internal variables like the adjustment
        # need to be calculated.  

    def calculate_size(self):
        # height is the tricky one.

        if self.type_ == FLAT:
            if self.tip: center_hour = 0 + self.tip[1]/15
            else: center_hour = 0

            print (center_hour)

            maxy = self.sundec_to_xy(23.45,center_hour)
            miny = self.sundec_to_xy(-23.45,center_hour)
            print (miny, maxy)


    def date_to_xy(self, day_number, rel_solar_hour):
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
        return sundec_to_xy(sun_declination(day_number),rel_solar_hour)

    def sundec_to_xy(self, sun_dec, rel_solar_hour):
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


            # if we're doing a precision one, we need to adjust for EOT.
            # TODO: remove this, we'll do eot adjustments before calling this method
            if self.precision_type != NORMAL:
                rel_solar_hour += self.eot_table[day_number][0]

            return (self.gnomon_height * rel_solar_hour * math.pi / 24, 
                    self.gnomon_height * math.tan(math.radians(sun_dec))/2)

    def set_dateline_function(self):
        self.dateline = dateline.get_function(self.latitude, self.tip)

    def get_dates(self):
        pass

    def date_line(self, date, startx, endx, step):
        lines = []

        points = []
        last = None
        angle = self.eot_table[date][1]
        for x in xrange(startx, int(endx),step):
            y = dateline_func(x, angle)
            if y == None:
                points.append((x,0))
                points and lines.append(points)
                points = []
            else:
                #optionally cap line lengths to a particular radius for round
                #charts
                distance = x**2 + (y-y_center) **2

                # TODO, this can only handle line arcs leaving the bounding circle
                # but if we scan from left to right, we will enter, then leave
                # the circle, so we probably need to do something like what we
                # did with the timeline to handle both cases.
                if self.chart_radius and distance > self.chart_radius:
                    if last:
                        # try to calculate the intercept of this line segment
                        # with the radius.

                        dx = x - last[0]
                        dy = y - last[1]
                        m = float(dy)/float(dx)
                        n = -last[0] * m + last[1]

                        if x < 0: sign=-1
                        else: sign = 1

                        nx = (m * (y_center - n) + sign*math.sqrt(
                                    -y_center**2 + 2*y_center*n + \
                                    self.chart_radius + m**2*self.chart_radius - n**2)) \
                              / (1+m**2)
                        
                        #print (last[0],nx,x)
                        #points.append((nx,dateline_func(nx,angle)))
                        # Faster
                        points.append((nx,nx * m + n))

                        #TODO: return these somehow, so the drawing routines can know
                        #where they can put date labels around the edges of the circle
                    points and lines.append(points)
                    points = []
                    last = None
                    break
                last = (x,y)
                points.append((x,y))

        points and lines.append(points)


        return lines

    def hour_line(self, hour, start_day, end_day):
        # calculate the hour lines, adjusted for the equation of time.

        if 'eot' in kwargs:
            eot = True
            del kwargs['eot']
        else:
            eot = False


        # TODO: if there is no eot adjustment, just draw straight lines


        points = []
        last = None
        last_distance = 0
        for d in xrange(days[0], days[1], SMALLEST_DATE):
            if d == 0: continue # not sure if this is correct, but 0 overlaps with 366
            # look up mean time adjustments (x), and also sun relative declination (y)
            (x,y) = eot_table[d]

            if not eot: x = 0
            x = hour + x/60.0
            point = _sh(x - adjustment ,y)
            
            if not point: continue

            # calculate squared distance from center of chart
            distance = point[0]**2 + (point[1]-y_center) **2

            if self.chart_radius:
                # if we're using a boundary circle to contain the chart,
                # we only want to draw the lines that are within that 
                # circle, and lines that cross the circle can be clipped.

                if distance > self.chart_radius and last_distance <= self.chart_radius or \
                   last_distance > self.chart_radius and distance <= self.chart_radius: 
                    # if the line segment crosses the circle boundary,
                    # clip it.
                    if last:
                        dx = point[0] - last[0]
                        dy = point[1] - last[1]
                        m = float(dy)/float(dx)
                        n = -last[0] * m + last[1]
    
                        if x < 0: sign=-1
                        else: sign = 1
    
                        if (-y_center**2 + 2*y_center*n + \
                            self.chart_radius + m**2*self.chart_radius - n**2) < 0:
                            # for some reason the line segment doesn't intersect the
                            # circle boundary so we'll ignore it
                            pass
                        else:
                            # TODO: what about negative version of sqrt? When will that occur?
                            # maybe if the line crosses the circle twice?
                            nx = (m * (y_center - n) + sign*math.sqrt(
                                        -y_center**2 + 2*y_center*n + \
                                         self.chart_radius + m**2*self.chart_radius - n**2)) \
                                 / (1+m**2)
                            ny = m*nx + n
                            points.append((nx,ny))
                    if last_distance > self.chart_radius and distance <= self.chart_radius:
                        # if the line segment was *entering* the circle interior,
                        # we need to draw the current point as well as the 
                        # calculated clipped point above.  
                        points.append(point)
                    else:
                        # if the line was *leaving" the circle interior, this point
                        # was already drawn, and now we can stop drawing.
                        points and gridlines.add(dwg.polyline( points, fill='none', **kwargs))
                        points = []
                else:
                    if not distance > self.chart_radius:
                        points.append( point)
            elif not point or point[0] < minx or point[0]>maxx or \
               point[1] < miny or point[1]>maxy:
                points and gridlines.add(dwg.polyline( points, fill='none', **kwargs))
                points = []
            else:
                points.append( point )
            last = point
            last_distance = distance

        points and gridlines.add(dwg.polyline( points, fill='none', **kwargs))

        pass


SMALLEST_TIME = 10 # smallest date line segments in minutes
SMALLEST_DATE = 4 # smallest unit of each hour line segment in days

if __name__ == "__main__":
    import sys
    s = Sundial(longitude=-111.71,latitude=49.87, timezone=-7, type=FLAT, tip=(0,15)) 
    s.calculate_size()
    sys.exit(0)

    import argparse
    import time

    def rotate_tuple(s):
        try:
            parts = s.split(',')
            if len(parts) !=2: raise ValueError
            x,y = map(float, parts)
            return x,y
        except ValueError:
            raise argparse.ArgumentTypeError("rotation must be \"x,y\" where x and y are numbers")


    parser = argparse.ArgumentParser(description="Generate an svg sundial diagram for a half cylinder of a given diameter.  Unless specified, the default chart is intended for a circular half pipe type of sundial.")

    parser.add_argument('-m', 
                        action='store_true',
                        help='use millimetres as the units for specified diameter',
                        )

    parser.add_argument('--output', '-o', metavar='SVGFILE',
                        action='store',
                        help='Write to file SVGFILE, otherwise emit svg xml stream to stdout',
                        )

    parser.add_argument('--longitude', '-l', metavar='LONGITUDE',
                        action='store',
                        type=float,
                        help='Calculate solar noon adjustment mark based on this longitude and the time zone specified with -t or the system\'s default time zone.  Should be a decimal number.',
                        )

    parser.add_argument('--latitude', '-a', metavar='LATITUDE',
                        action='store',
                        type=float,
                        help='Adjust flat projections for this latitude. Should be a decimal number.',
                        )

    parser.add_argument('--timezone', '-t', metavar='TIMEZONE',
                        action='store',
                        type=float,
                        help='Calculate solar noon adjustment mark based on longitude, and this timezone, presented as an number based on GMT.  For example, -7, or -3.5.',
                        )

    parser.add_argument('--precision', '-p',
                        action='store_true',
                        help = 'Construct a precision diagram, that warps the grid to include analemma adjustments. Can only produce half a year at a time.',
                        )

    parser.add_argument('--type', '-y',
                        action='store',
                        help = 'Specify which projection to generate. One of flat, inclined, or cylindrical.  Default is cylindrical.  A flat chart requires that you also specify the latitude arguement.',
                        )

    parser.add_argument('--rotate', '-r', metavar = 'X_Y',
                        action='store',
                        type=rotate_tuple,
                        help = 'When projecting flat, rotate projection from flat by tuple x,y'
                        )

    parser.add_argument('--season', '-s', metavar='SEASON',
                        action='store',
                        default=0,
                        help='When using -p, construct a diagram for the half of the year that contains this season. Valid options are spring, summer, fall, winter, or 0 for first half, 1 for second half.',
                        )

    parser.add_argument('--mark-every-days', '-d', metavar='DAYS',
                        action='store',
                        default = None,
                        type=int,
                        help='Mark every DAYS day on the precision chart, not just every week',
                        )

    parser.add_argument('diameter', metavar='DIAMETER',
                        action='store',
                        type=float,
                        help='Construct a diagram that fits the inside of a half cylinder of specified diameter in inches, unless -m is used to select mm. If not specified, generates a diagram for a 6" cylinder.',
                        nargs='?',
                        )

    args = parser.parse_args()
    if not args.diameter:

        diameter = 6 * 25.4 #mm/inch
    else:
        diameter = args.diameter
        if not args.m:
            diameter *= 25.4 #convert inches to mm

    if args.timezone and not args.longitude:
        print ("Error! If you specify a timezone you must also specify a specific longitude")
        print ("to base solar noon corrections off of.  Use -h to view usage arguments.")
        print ()
        sys.exit(1)

    if args.longitude and not args.timezone:
        args.timezone = time.timezone / -3600

    if args.season:
        if args.season.lower() == 'spring' or args.season.lower() == 'winter':
            args.season = WINTER_SPRING
        elif args.season.lower() == 'summer' or args.season.lower() == 'fall':
            args.season = SUMMER_FALL
        else:
            try:
                args.season = int(args.season)
                if args.season < 0 or args.season > 1:
                    args.season = None
            except ValueError:
                args.season = None
            if args.season is None:
                print ("Error! You must specify an argument to season that is one of:")
                print ("winter, spring, summer, fall, 0, or 1.")
                print ()
                sys.exit(1)

    # if not args.timezone: get it from the default system time zone

    #if args.flat or args.vertical and not args.latitude:
    #    print ("Error! You must specify a latitude when requesting a flat or")
    #    print ("or vertical projection.")
    #    sys.exit(1)

    sundial_type = CYLINDRICAL

    if args.type:
        if args.type.lower() == 'inclined':
            sundial_type = INCLINED
        elif args.type.lower() == 'flat':
            sundial_type = FLAT

    if args.precision:
        dwg = svg_sundial_precision(diameter,which_half=args.season, sundial_type=sundial_type, latitude=args.latitude, longitude=args.longitude,timezone=args.timezone, mark_every_days=args.mark_every_days, tip = args.rotate)
    else:
        dwg = svg_sundial(diameter,sundial_type=sundial_type, latitude=args.latitude, longitude=args.longitude,timezone=args.timezone)

    if not args.output:
        print(dwg.tostring())
    else:
        dwg.saveas(args.output)

