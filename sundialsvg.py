#!/usr/bin/python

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
import linesegment
import sundial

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

#TODO: Edge cases: equator,vertical east or west facing (chart should be vertical)
#                  north and south poles. Figure out how to center chart, size

CYLINDRICAL=0
FLAT=1


SMALLEST_TIME = 10 # smallest date line segments in minutes
SMALLEST_DATE = 3 # smallest unit of each hour line segment in days

def svg_sundial_precision(diameter, 
                          latitude,
                          longitude,
                          timezone, 
                          sundial_type,
                          precision_type,
                          **kwargs):
    """
        Construct a sundial diagram to place on the inside of a half cylinder.
        Returns an svgwrite object that can be written to file with .saveas(), 
        or converted to a string with .tostring().

        diameter is the diameter of the cylinder in millimetres, or distance from the
        gnomon to the surface.

        which_half is either WINTER_SPRING, or SUMMER_FALL.  We can only generate
        one half of the year at a time (otherwise it's a mess!)

        longitude is the longitude of the placement of the sundial in decimal
        format.

        timezone is the timezone relative to GMT as an integer. For example,
        MST is -7.  Do not use DST time zones, since the scale on the sundial
        already has a set of numbers for DST.

        If no longitude and timezone are specified, the sundial will assume
        no difference between clock noon and solar noon.

        The following kwargs are recognized:
        mark_every_days - mark off every so many days starting at the beginning of the year
        mark_sundays - if True, marks off Sundays in blue, for the current year

    """

    tip = kwargs.get('tip',None)
    time24 = kwargs.get('time24',True)
    mark_every_days = kwargs.get('mark_every_days',None)
    mark_sundays = kwargs.get('mark_sundays',True)
    which_half = kwargs.get('precision_season', sundial.FULL_YEAR)

    year = datetime.datetime.now().year

    if sundial_type == FLAT:
        make_sundial = sundial.FlatSundial
    else:
        make_sundial = sundial.CylindricalSundial

    sd = make_sundial (latitude = latitude,
                       precision_type = precision_type,
                       precision_season = which_half, 
                       gnomon_height = diameter,
                       rot = tip,
                       coord = sundial.SVG)

    if not longitude is None and not timezone is None:
        adjustment=(timezone * 15 - longitude)/15
        hours_adjustment = int(adjustment)
        adjustment = adjustment - hours_adjustment
    else:   
        adjustment=0
        hours_adjustment = 0

    def _sh(hour, sundec):
        return sd.sundec_hour_to_xy(sundec, hour)

    # customize things based on projection requested.
    y_offset=0.5
    if sundial_type == FLAT:
        width = 9*diameter
        height = 5*diameter
    
        print ("Center hour is: %f" % sd.center_hour())

        center_hour = sd.center_hour() - adjustment

        angle = -23.45
        # if we're near the arctic circle, some of the dates never touch
        # the sundial!  TODO: What about upside down charts?
        while True:
            top = _sh(center_hour,angle)
            if not top: angle -= 1
            else: break

        #TODO: handle the positive angles (very south latitudes)

        bottom = _sh(center_hour,23.45)
        middle = (top[1]-bottom[1])/2+bottom[1]
        print ('bottom is ', bottom)
        print ('top is ', top)

        #print (top[1],abs(middle),bottom[1])
        #print (height)


        y_offset =  0.5-(middle/height/1.25)

        print (y_offset)
        if y_offset < 0: 
            y_offset = 0.1
        if y_offset > 1: 
            y_offset = 0.9
        print (y_offset)

    else:
        center_hour = 0 
        # default is cylindrical

        width = diameter * math.pi / 2
        height = diameter / 2 * math.tan(math.radians(MAX_SUN_DEC)) * 2


    # These width numbers are a bit dodgy.
    # need to look into this and make it more sane.
    hw = width / 2
    hh = height / 2
    minx = -hw*1.10
    maxx = width*1.10 - -minx

    #miny = -hh*1.25
    miny = -(height * 1.25 * y_offset)
    maxy = height*1.25 - -miny

    y_center = miny+(maxy-miny)/2

    #make it 10x8 inches
    if width/height > 1.25:
        # bound width to 10
        page_height = 10 * height/width *inch
        page_width =  10 *inch
    else:
        page_height = 8 *inch
        page_width = 8  * width/height * inch

    size = (page_width, page_height)
    width = width * 1.10
    height = height * 1.25


    #print (size, minx, miny, width, height)
    dwg = svgwrite.Drawing('/tmp/sundial.svg', size=size)
    dwg.viewbox(minx=minx,miny=miny,width=width,height=height)

    # Add stylesheet for non-scaling stroke
    dwg.defs.add(dwg.style("""
.non-scaling-stroke {
    vector-effect: non-scaling-stroke;
}
"""))

    gridlines = dwg.g(id='gridlines', stroke='black', style='stroke-linecap:square', stroke_width='1.5pt')

    hourlabels = gridlines.add(dwg.g(font_size=width/12.0/6.0,
                                     font_family='Arial,sans serif',
                                     font_weight='bold',
                                     fill='black',
                                     stroke='none'
                                     ))
    labels = dwg.g(font_size=width/12.0/6.0, font_family='"Times New Roman",Georgia,times,Serif', fill='black', stroke='none')
    small_labels = dwg.g(font_size=width/12.0/8.0, font_family='"Times New Roman",Georgia,times,Serif', fill='black', stroke='none')

    """
    labels.add(dwg.text('DST', _sh(-1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(-3.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(3.5, 27), text_anchor='middle'))
    """

    test_radius = ((width/2/1.10))**2
    test_radius2 = (width/2/1.10)

    if sundial_type == FLAT:
        gridlines.add(dwg.circle(center=(0,y_center),r=(test_radius2), fill="none", class_='non-scaling-stroke'))

    # convenience closure function to project the horizontal lines onto the surface
    # according to our type (cylinder, flat, inclined, etc).

    def _horiz_line_at (angle, **kwargs):
        # all kwargs excetp eot_offset passed to the line drawing function

        if 'eot_offset' in kwargs:
            eot_offset = kwargs['eot_offset']
            del kwargs['eot_offset']
        else:
            eot_offset = 0

        if 'radius' in kwargs:
            radius = kwargs['radius']
            del kwargs['radius']
        else:
            radius = None

        # Add non-scaling-stroke class to all lines
        kwargs['class_'] = 'non-scaling-stroke'

        #gridlines.add(dwg.polyline(points, fill = 'none', stroke='red'))

        if sundial_type == CYLINDRICAL:
            gridlines.add(dwg.line(start=_sh(-6+eot_offset/60,angle), end=_sh(6+eot_offset/60,angle), **kwargs))
        else:

            paths = sd.sundec_line(angle, int(minx), int(maxx), SMALLEST_TIME)

            if radius:
                paths = linesegment.clip_paths_to_circle(paths, (0,y_center), radius)

            for path in paths:
                gridlines.add(dwg.polyline(path, fill = 'none', **kwargs))

    def _timeline_at(hour, **kwargs):
        # calculate the hour lines, adjusted for the equation of time.

        if 'radius' in kwargs:
            radius = kwargs['radius']
            del kwargs['radius']
        else:
            radius = None

        if 'eot' in kwargs:
            eot = True
            del kwargs['eot']
        else:
            eot = False

        # Add non-scaling-stroke class to all lines
        kwargs['class_'] = 'non-scaling-stroke'

        # TODO.  There's a bug in linesegment.clip.  When I do a cylindrical, non-
        # precision sundial chart, the path gets clipped all weird.
        paths = sd.hour_line_for_days(hour-adjustment, sundial.days[which_half][0],
                                      sundial.days[which_half][1], SMALLEST_DATE)
        if radius and sundial_type == FLAT:
            paths = linesegment.clip_paths_to_circle(paths,(0,y_center),radius)

        #print (paths)
        for path in paths:
            gridlines.add(dwg.polyline(path, fill = 'none', **kwargs))


    def _find_hours():
        if sundial_type == CYLINDRICAL:
            return (-6,6)
        
        minhour = 0
        maxhour = 0
        for h in range(-12,12):
            point = _sh(h,23.45)
            if point and (point[0] > minx or point[0] < miny):
                if h < minhour: minhour = h
                if h > maxhour: maxhour = h
            point = _sh(h,-23.45)
            if point and (point[0] > minx or point[0] < miny):
                if h < minhour: minhour = h
                if h > maxhour: maxhour = h

        return (minhour,maxhour+2)
    
    if sundial_type != CYLINDRICAL:
        minhour, maxhour = _find_hours()
    else:
        minhour=-6
        maxhour=7

    # Draw analemma for cylindrical non-precision sundials
    if sundial_type == CYLINDRICAL and precision_type == sundial.NORMAL:
        analemma_points = []
        month_markers = []  # Store (point, month_name) tuples

        for d in xrange(1, 367):
            point = sd.date_hour_to_xy(d, center_hour - adjustment)
            if point:
                analemma_points.append(point)

                # Check if this is the 1st day of a month
                date = datetime.datetime.strptime("%d %d" % (year, d), '%Y %j')

                day_of_month = int(date.strftime('%d'))
                if day_of_month == 1:
                    month_markers.append((point, date.strftime('%b'), date.month))

        # Draw the blue analemma line
        if analemma_points:
            gridlines.add(dwg.polyline(analemma_points, fill='none', stroke='blue',
                                      stroke_width='1.5pt', class_='non-scaling-stroke'))

        # Draw month markers (red circles with black centers) and labels
        for point, month_name, month_num in month_markers:
            # Red outer circle
            gridlines.add(dwg.circle(center=point, r=width/12.0/12.0, fill='red',
                                    stroke='red', stroke_width='0.5pt', class_='non-scaling-stroke'))
            # Black inner circle
            gridlines.add(dwg.circle(center=point, r=width/12.0/18.0, fill='black',
                                    stroke='none'))
            # Month label (smaller than small_labels)
            # Months 1,2,3,4,7,8 go on the left, others on the right
            if month_num in [1, 2, 3, 4, 7, 8]:
                label_x = point[0] - width/12.0/8.0
                text_anchor = 'end'
            else:
                label_x = point[0] + width/12.0/8.0
                text_anchor = 'start'

            small_labels.add(dwg.text(month_name, (label_x, point[1]),
                                     font_size=width/12.0/10.0, text_anchor=text_anchor,
                                     fill='black', stroke='none'))

    # place line-up marks so the cylinder's rotation can compensate
    # for the difference between solar noon and clock noon.
    if sundial_type == CYLINDRICAL:
        gridlines.add(dwg.line(start=_sh(adjustment,23.45), end=_sh(adjustment,29), stroke_width='0.5pt', class_='non-scaling-stroke'))
        gridlines.add(dwg.line(start=_sh(adjustment,-23.45), end=_sh(adjustment,-29), stroke_width='0.5pt', class_='non-scaling-stroke'))
        # Other charts have this compensation built in

    if sundial_type == FLAT:
        # mark the place and length of the gnomon
        gridlines.add(dwg.line(start=(-width/50,0),end=(width/50,0), stroke_width='0.5pt', class_='non-scaling-stroke'))
        gridlines.add(dwg.line(start=(0,0),end=(0,diameter), stroke_width='0.5pt', class_='non-scaling-stroke'))


        # if the chart is inverted, we have to use negative angles
        # TODO this isn't quite right with the tip in there. Instead, measure
        # distance from +/- 23.45 to gnomon_intersect and choose the shortest one

        if tip and (tip[0] + latitude) > 90 or latitude < 0:
            start_angle = -23.45
            end_angle = -90
        else:
            start_angle = 23.45
            end_angle = 90
            
            #gridlines.add(dwg.line(start=(-width/50,diameter/math.tan(math.radians(latitude))),end=(width/50,diameter/math.tan(math.radians(latitude))), stroke_width='0.5pt'))


    # mark off special days, like the beginning of a month, sundays, or
    # an arbitrary grid of days.
    for d in xrange(*sundial.days[which_half]):
        
        if d == 0: continue
        if d<1:
            date = datetime.datetime.strptime("%d %d" % (year-1,d+366), '%Y %j', )
        else:
            date = datetime.datetime.strptime("%d %d" % (year,d), '%Y %j', )
        (eot,sun) = sundial.eot_table[d]
        
        eot = 0


        day_of_month = int(date.strftime('%d'))
        day_of_week = int(date.strftime('%w'))

        if day_of_month == 1:
            # mark the first day of the year
            _horiz_line_at(sun,eot_offset=eot, radius=test_radius)

            # TODO: use css to move the anchor points rather than kludge in sun declination offsets

            if which_half:
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(-3+ center_hour + eot/60.0,sun-.5), text_anchor = 'middle'))

                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(3 + center_hour + eot/60.0,sun-.5), text_anchor = 'middle'))
            else:
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(-3 + center_hour + eot/60.0,sun+1.5), text_anchor = 'middle'))
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(3 + center_hour + eot/60.0,sun+1.5), text_anchor = 'middle'))
        elif mark_sundays and day_of_week == 0:
            # mark the sundays
            _horiz_line_at(sun,eot_offset=eot,stroke_width="0.5pt",stroke="blue", radius=test_radius)
        elif mark_every_days and (d % mark_every_days) == 0:
            # mark every mark_every_days number of days with a line.
            # for big charts you can mark each day.
            _horiz_line_at(sun,eot_offset=eot,stroke_width="0.5pt", radius=test_radius)

    # TODO, what if minhour or maxhour wraps around (say for doing a sundial
    # that reports time in another time zone.  Correct for this.

    # start in the center of the chart and go out in either direction.  In other words,
    # the hour mark 12 + adjustment is center?

    gnomon_intersect = sd.gnomon_intersect()

    for h in range(minhour,maxhour):
    #for h in range(-1,1):
        hourlabel_pos = _sh(h-adjustment,-25)
        if hourlabel_pos: 
            hour = (h + 12 + hours_adjustment) % 24
            if hour == 0: hour = 24
            #if not time24:
            #    if hour > 12: 
            #        hour -= 12
            #        hourlabels.add(dwg.text("%d pm" % (hour), hourlabel_pos, text_anchor="middle"))
            #    else:
            #        hourlabels.add(dwg.text("%d am" % (hour), hourlabel_pos, text_anchor="middle"))
            if not time24 and hour > 12: 
                hour -= 12
            hourlabels.add(dwg.text("%d" % (hour), hourlabel_pos, text_anchor="middle", alignment_baseline = "hanging"))


        hourlabel_pos = _sh(h-adjustment,27)
        if hourlabel_pos: 
            hour = (h + 13 + hours_adjustment) % 24
            if hour == 0: hour = 24
            if not time24 and hour > 12: hour -= 12
            hourlabels.add(dwg.text("%d" % (hour), hourlabel_pos, text_anchor="middle", alignment_baseline="auto"))

        # calculate the hour lines, adjusted for the equation of time.
        _timeline_at(h,radius=test_radius,eot=True)

        if sundial_type == FLAT:
            hour_mark = _sh(h-adjustment,start_angle)

            # mark lines from hour to gnomon intersection
            if hour_mark and gnomon_intersect:
                gridlines.add(dwg.line(start=hour_mark,end=gnomon_intersect, stroke_width='1.5pt', class_='non-scaling-stroke'))
                angle = math.degrees(math.atan2(-hour_mark[0]+gnomon_intersect[0],hour_mark[1]-gnomon_intersect[1])) + 180
        #break

        if h == maxhour-1: continue

        # mark off the 15 minute intervals between hours
        for m in range(15,60,15):
            _timeline_at(h+m/60.0,radius=test_radius,stroke_width='0.5pt', eot=True)


    #intersect = _sh(0,end_angle)
    #if intersect: print ("intersect: %f, %f" % intersect)
    #intersect = sd.gnomon_intersect()
    #if intersect: print ("intersect: %f, %f" % intersect)

    dwg.add(gridlines)
    dwg.add(labels)
    dwg.add(small_labels)

    return dwg

    

if __name__ == "__main__":
    import argparse
    import sys
    import time

    def rotate_tuple(s):
        try:
            parts = s.split(',')
            if len(parts) <2 and len(parts)>3: raise ValueError
            return map(float, parts)
        except ValueError:
            raise argparse.ArgumentTypeError("rotation must be \"x,y,z\" where x, y, and z, are numbers")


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

    parser.add_argument('--rotate', '-r', metavar = 'X_Y_Z',
                        action='store',
                        type=rotate_tuple,
                        help = 'When projecting flat, rotate projection from flat by tuple x,y,z'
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
            args.season = sundial.WINTER_SPRING
        elif args.season.lower() == 'summer' or args.season.lower() == 'fall':
            args.season = sundial.SUMMER_FALL
        elif args.season.lower() == 'all' or args.season.lower() == 'full':
            if args.precision:
                args.season = sundial.FULL_YEAR
            else:
                args.season = sundial.WINTER_SPRING
        else:
            try:
                args.season = int(args.season)
                if args.season < 0 or args.season > 2:
                    args.season = None
            except ValueError:
                args.season = None
            if args.season is None:
                print ("Error! You must specify an argument to season that is one of:")
                print ("winter, spring, summer, fall, all, 0, 1, or 2.")
                print ()
                sys.exit(1)

    # if not args.timezone: get it from the default system time zone

    #if args.flat or args.vertical and not args.latitude:
    #    print ("Error! You must specify a latitude when requesting a flat or")
    #    print ("or vertical projection.")
    #    sys.exit(1)

    sundial_type = CYLINDRICAL

    if args.type:
        if args.type.lower() == 'flat':
            sundial_type = FLAT
            if not 'rotate' in args:
                args.rotate = (0,0,0)
    

    if args.precision:
        precision_type = sundial.PRECISION
    else:
        precision_type = sundial.NORMAL

    if args.rotate:
        args.rotate = tuple(args.rotate)

    dwg = svg_sundial_precision(diameter,
                                args.latitude,
                                args.longitude,
                                args.timezone,
                                sundial_type, 
                                precision_type,
                                precision_season=args.season,
                                mark_every_days=args.mark_every_days, 
                                tip = args.rotate,
                               )

    if not args.output:
        print(dwg.tostring())
    else:
        dwg.saveas(args.output)

