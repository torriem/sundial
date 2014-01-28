from __future__ import print_function
from analemma import equation_of_time, sun_declination, MAX_SUN_DEC
import svgwrite
from svgwrite import mm
import math
import datetime

WINTER=0
SPRING=0
FALL=1
SUMMER=1

def svg_sundial_face(diameter, longitude=None, timezone=None):
    """
        Construct a sundial diagram to place on the inside of a half cylinder.
        Returns an svgwrite object that can be written to file with .saveas(), 
        or converted to a string with .tostring().

        diameter is the diameter of the cylinder in millimetres.

        longitude is the longitude of the placement of the sundial in decimal
        format.

        timezone is the timezone relative to GMT as an integer. For example,
        MST is -7.  Do not use DST time zones, since the scale on the sundial
        already has a set of numbers for DST.

        If no longitude and timezone are specified, the sundial will assume
        no difference between clock noon and solar noon.
    """

    year = datetime.datetime.now().year

    width = diameter * math.pi / 2
    height = diameter / 2 * math.tan(math.radians(MAX_SUN_DEC)) * 2

    if not longitude is None and not timezone is None:
        adjustment=(timezone * 15 - longitude)/15
    else:   
        adjustment=None

    hw = width / 2
    hh = height / 2

    def _sh (x, y):
        """
            x is in hours, y is in degrees
        """
        return (x*width/12,math.tan(math.radians(y))*diameter/2 )

    def _sa (x,y):
        """
            x is in minutes, y is in degrees
        """
        return (x*width/60.0/12.0, math.tan(math.radians(y))*diameter/2 )

    # the file won't actually be written here, but we need to supply a file name
    dwg = svgwrite.Drawing('/tmp/sundial.svg', size=(width*1.10*mm, height*1.25*mm))
    dwg.viewbox(minx=-hw*1.10,miny=-hh*1.25,width=width*1.10,height=height*1.25)

    gridlines = dwg.g(id='gridlines', stroke='black', style='stroke-linecap:square', stroke_width='0.5pt')

    hourlabels = gridlines.add(dwg.g(font_size=width/12.0/4.0, 
                                     font_family='Times New Roman",Georgia,times,Serif',
                                     ))
    labels = dwg.g(font_size=width/12.0/6.0, font_family='"Times New Roman",Georgia,times,Serif')
    small_labels = dwg.g(font_size=width/12.0/8.0, font_family='"Times New Roman",Georgia,times,Serif')

    labels.add(dwg.text('DST', _sh(-1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(-3.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(3.5, 27), text_anchor='middle'))
    small_labels.add(dwg.text('Add minutes', _sh(-.5, -0.5), text_anchor='middle'))
    small_labels.add(dwg.text('Substract minutes', _sh(.5, 2), text_anchor='middle'))
    labels.add(dwg.text('Dec 22', _sh(-2.5,-21.5), text_anchor='middle'))
    labels.add(dwg.text('Dec 22', _sh(2.5,-21.5), text_anchor='middle'))
    labels.add(dwg.text('Jan 21', _sh(-2.5,-18), text_anchor='middle'))
    labels.add(dwg.text('Nov 22', _sh(2.5,-18), text_anchor='middle'))
    labels.add(dwg.text('Feb 22', _sh(-2.5,-8), text_anchor='middle'))
    labels.add(dwg.text('Oct 21', _sh(2.5,-8), text_anchor='middle'))
    labels.add(dwg.text('Mar 21', _sh(-2.5,-0.5), text_anchor='middle'))
    labels.add(dwg.text('Sep 23', _sh(2.5,-0.5), text_anchor='middle'))
    labels.add(dwg.text('Aug 26', _sh(-2.5,10), text_anchor='middle'))
    labels.add(dwg.text('Apr 18', _sh(2.5,10), text_anchor='middle'))
    labels.add(dwg.text('Jul 24', _sh(-2.5,19.5), text_anchor='middle'))
    labels.add(dwg.text('May 21', _sh(2.5,19.5), text_anchor='middle'))
    labels.add(dwg.text('Jun 21', _sh(-2.5,23.0), text_anchor='middle'))
    labels.add(dwg.text('Jun 21', _sh(2.5,23.0), text_anchor='middle'))
  
    for h in range(-6,7):
        gridlines.add(dwg.line(start=_sh(h,-23.45),end=_sh(h,23.45)))
        if h == -6:
            align='start'
        elif h == 6:
            align='end'
        else:
            align='middle'

        hourlabels.add(dwg.text("%d" % (h+12) ,_sh(h,-25),text_anchor=align))
        hourlabels.add(dwg.text("%d" % (h+13) ,_sh(h,27),text_anchor=align))
        #hg.add(dwg.text("%d" % (h+13) ,_sh(h,25),style='text-anchor:middle; dominant-baseline: hanging;'))

        if h == 6: continue
        for m in range(15,60,15):
            gridlines.add(dwg.line(start=_sh(h+m/60.0,-23.45),end=_sh(h+m/60.0,23.45),
                                   stroke='gray', stroke_width='0.1pt'))

        if h == -1:
            for m in [ 50, 55]:
                gridlines.add(dwg.line(start=_sh(h+m/60.0,-23.45),end=_sh(h+m/60.0,23.45),
                                   stroke='darkgray', stroke_width='0.1pt'))
        if h == 0:
            for m in [ 5, 10]:
                gridlines.add(dwg.line(start=_sh(h+m/60.0,-23.45),end=_sh(h+m/60.0,23.45),
                                   stroke='darkgray', stroke_width='0.1pt'))
            



    #use_gridlines = dwg.use(gridlines)
    gridlines.add(dwg.line(start=_sh(-6,-23.45), end=_sh(6,-23.45)))
    gridlines.add(dwg.line(start=_sh(-6,-20), end=_sh(6,-20)))
    gridlines.add(dwg.line(start=_sh(-6,-10.4), end=_sh(6,-10.4)))
    gridlines.add(dwg.line(start=_sh(-6,10.6), end=_sh(6,10.6)))
    gridlines.add(dwg.line(start=_sh(-6,20.1), end=_sh(6,20.1)))
    gridlines.add(dwg.line(start=_sh(-6,23.45), end=_sh(6,23.45)))
    gridlines.add(dwg.line(start=_sh(-6,0), end=_sh(6,0)))

    if adjustment:
        gridlines.add(dwg.line(start=_sh(adjustment,23.45), end=_sh(adjustment,30)))


    dwg.add(gridlines)
    dwg.add(labels)
    dwg.add(small_labels)

    analemma = dwg.g(id='analemma',stroke='blue', stroke_width='0.5pt')

    points = []
    for d in xrange(357):
        x = equation_of_time(d)
        y = sun_declination(d)
        points.append( _sa(x,y) )

    analemma_line = dwg.polyline( points, fill='none')
    analemma.add(analemma_line)

    months = analemma.add(dwg.g(stroke='red'))
    
    #markers = []
    for x in range(1,13):
        first_of_month = datetime.date(year,x,1)
        doy = int(first_of_month.strftime('%j'))
        eot = equation_of_time(doy)
        sun = sun_declination(doy)
        if eot < 0:
            date = first_of_month.strftime('%b 1. ')
            align="end"
        else:
            align="start"
            date = first_of_month.strftime(' .%b 1')

        #marker = dwg.marker(insert=(0,0), size=(5,5))
        #marker.viewbox(minx=-5, miny=-5, width=10, height=10)
        #marker.add(dwg.circle((0, 0), r=5)).fill('red', opacity=0.5)
        months.add(dwg.circle( _sa(eot,sun), r=1))
        small_labels.add(dwg.text(date, _sa(eot,sun), text_anchor = align))
        


    #use_analemma = dwg.use(analemma)

    #use_analemma.scale(width/60.0/12.0, height/23.45/2)
    #dwg.add(use_analemma)
    dwg.add(analemma)

    return dwg

def svg_sundial_precision(diameter, which_half=WINTER, longitude=None, timezone=None, **kwargs):
    """
        Construct a sundial diagram to place on the inside of a half cylinder.
        Returns an svgwrite object that can be written to file with .saveas(), 
        or converted to a string with .tostring().

        diameter is the diameter of the cylinder in millimetres.

        which_half is either WINTER or SPRING, or FALL or SUMMER.  We can only generate
        one half of the year at a time (otherwise it's a mess!)

        longitude is the longitude of the placement of the sundial in decimal
        format.

        timezone is the timezone relative to GMT as an integer. For example,
        MST is -7.  Do not use DST time zones, since the scale on the sundial
        already has a set of numbers for DST.

        If no longitude and timezone are specified, the sundial will assume
        no difference between clock noon and solar noon.

    """

    year = datetime.datetime.now().year

    if which_half:
        # summer and fall
        days=(174,357)
    else:
        # winter and spring
        days = (-9,174)

    mark_every_days = kwargs.get('mark_every_days',None)

    width = diameter * math.pi / 2
    height = diameter / 2 * math.tan(math.radians(MAX_SUN_DEC)) * 2

    if not longitude is None and not timezone is None:
        adjustment=(timezone * 15 - longitude)/15
    else:   
        adjustment=0

    hw = width / 2
    hh = height / 2

    eot_table = {}
    for d in xrange(-10,377):
        x = equation_of_time(d)
        y = sun_declination(d)
        eot_table[d] = (x,y)
 

    def _sh (x, y):
        """
            x is in hours, y is in degrees
        """
        return (x*width/12,math.tan(math.radians(y))*diameter/2 )

    def _sa (x,y):
        """
            x is in minutes, y is in degrees
        """
        return (x*width/60.0/12.0, math.tan(math.radians(y))*diameter/2 )

    # the file won't actually be written here, but we need to supply a file name
    dwg = svgwrite.Drawing('/tmp/sundial.svg', size=(width*1.10*mm, height*1.25*mm))
    dwg.viewbox(minx=-hw*1.10,miny=-hh*1.25,width=width*1.10,height=height*1.25)

    gridlines = dwg.g(id='gridlines', stroke='black', style='stroke-linecap:square', stroke_width='0.5pt')

    hourlabels = gridlines.add(dwg.g(font_size=width/12.0/4.0, 
                                     font_family='Times New Roman,Georgia,times,Serif',
                                     ))
    labels = dwg.g(font_size=width/12.0/6.0, font_family='"Times New Roman",Georgia,times,Serif')
    small_labels = dwg.g(font_size=width/12.0/8.0, font_family='"Times New Roman",Georgia,times,Serif')

    labels.add(dwg.text('DST', _sh(-1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(-3.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(3.5, 27), text_anchor='middle'))
    #small_labels.add(dwg.text('Add minutes', _sh(-.5, -0.5), text_anchor='middle'))
    #small_labels.add(dwg.text('Substract minutes', _sh(.5, 2), text_anchor='middle'))

    for h in range(-6,7):
        if h == -6:
            align='start'
        elif h == 6:
            align='end'
        else:
            align='middle'

        hourlabels.add(dwg.text("%d" % (h+12) ,_sh(h,-25),text_anchor=align))
        hourlabels.add(dwg.text("%d" % (h+13) ,_sh(h,27),text_anchor=align))
        
        #hg.add(dwg.text("%d" % (h+13) ,_sh(h,25),style='text-anchor:middle; dominant-baseline: hanging;'))

        points = []
        for d in xrange(*days):
            (x,y) = eot_table[d]
            x = h + x/60.0
            points.append( _sh(x,y) )

        gridlines.add(dwg.polyline( points, fill='none'))

        #gridlines.add(dwg.line(start=_sh(h,-23.45),end=_sh(h,23.45)))
        if h == 6: continue

        for m in range(15,60,15):
            points = []
            for d in xrange(-9,174):
                (x,y) = eot_table[d]
                x = h + m/60.0 + x/60.0
                points.append( _sh(x,y) )

            gridlines.add(dwg.polyline(points, fill='none',
                                   stroke_width='0.1pt'))

        #if h == -1:
        #    for m in [ 50, 55]:
        #        gridlines.add(dwg.line(start=_sh(h+m/60.0,-23.45),end=_sh(h+m/60.0,23.45),
        #                           stroke='darkgray', stroke_width='0.1pt'))
        #if h == 0:
        #    for m in [ 5, 10]:
        #        gridlines.add(dwg.line(start=_sh(h+m/60.0,-23.45),end=_sh(h+m/60.0,23.45),
        #                           stroke='darkgray', stroke_width='0.1pt'))
            


    #use_gridlines = dwg.use(gridlines)
    gridlines.add(dwg.line(start=_sh(-6,-23.45), end=_sh(6,-23.45), stroke_width='0.1pt'))
    #gridlines.add(dwg.line(start=_sh(-6,-20), end=_sh(6,-20)))
    #gridlines.add(dwg.line(start=_sh(-6,-10.4), end=_sh(6,-10.4)))
    #gridlines.add(dwg.line(start=_sh(-6,10.6), end=_sh(6,10.6)))
    #gridlines.add(dwg.line(start=_sh(-6,20.1), end=_sh(6,20.1)))
    gridlines.add(dwg.line(start=_sh(-6,23.45), end=_sh(6,23.45), stroke_width='0.1pt'))
    #gridlines.add(dwg.line(start=_sh(-6,0), end=_sh(6,0)))

    gridlines.add(dwg.line(start=_sh(adjustment,23.45), end=_sh(adjustment,29), stroke_width='0.2pt'))
    gridlines.add(dwg.line(start=_sh(adjustment,-23.45), end=_sh(adjustment,-29), stroke_width='0.2pt'))


    dwg.add(gridlines)
    dwg.add(labels)
    dwg.add(small_labels)

    for d in xrange(*days):
        eot = equation_of_time(d)
        sun = sun_declination(d)
        if d<1:
            date = datetime.datetime.strptime("%d %d" % (year-1,d+366), '%Y %j', )
        else:
            date = datetime.datetime.strptime("%d %d" % (year,d), '%Y %j', )

        day_of_month = int(date.strftime('%d'))
        day_of_week = int(date.strftime('%w'))

        if day_of_week == 0:
            gridlines.add(dwg.line(start=_sh(-6 + eot/60.0,sun), end=_sh(6 + eot/60.0,sun),
                                   stroke_width="0.1pt",stroke="blue"))
        elif day_of_month == 1:
            gridlines.add(dwg.line(start=_sh(-6 + eot/60.0,sun), end=_sh(6 + eot/60.0,sun)))
        elif mark_every_days and (d % mark_every_days) == 0:
            # mark every mark_every_days number of days with a line.
            # for big charts you can mark each day.
            gridlines.add(dwg.line(start=_sh(-6 + eot/60.0,sun), end=_sh(6 + eot/60.0,sun),
                                   stroke_width="0.1pt"))
            
    return dwg

    

if __name__ == "__main__":
    import argparse
    import sys
    import time

    parser = argparse.ArgumentParser(description="Generate an svg sundial diagram for a half cylinder of a given diameter.")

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
                        help='Calculate solar noon adjustment mark based on this longitude and the time zone specified with -t or the system\'s default time zone.',
                        )

    parser.add_argument('--timezone', '-t', metavar='TIMEZONE',
                        action='store',
                        type=float,
                        help='Calculate solar noon adjustment mark based on longitude, and this timezone, presented as an number based on GMT.  For example, -7, or -3.5.',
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

    # if not args.timezone: get it from the default system time zone

    dwg = svg_sundial_precision(diameter,args.longitude,args.timezone,mark_every_days=7)

    if not args.output:
        print(dwg.tostring())
    else:
        dwg.saveas(args.output)

