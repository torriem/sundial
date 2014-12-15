#!/usr/bin/python2

"""
    Cylindrical sundial chart generator

    Copyright 2014 Michael Torrie <torriem@gmail.com>
    All rights reserved.
    Code licensed under the GPLv3. That's right.  The GPLv3.
    http://gplv3.fsf.org/
"""

# Python 3.3 compatibility
from __future__ import print_function
from six.moves import xrange

from analemma import equation_of_time, sun_declination, MAX_SUN_DEC, sun_rise_set
import vector
import dateline

try:
    import svgwrite
    from svgwrite import mm
except ImportError:
    # if system copy isn't available, try using our local copy
    import sys
    import os
    sys.path.append(os.path.dirname(__file__) + '/local_packages')
    import svgwrite
    from svgwrite import mm

import math
import datetime
import numpy as np

WINTER_SPRING=0
SUMMER_FALL=1

CYLINDRICAL=0
INCLINED=1
FLAT=2


class Sundial(object):
    """
        Class to calculate the lines of a sundial.  Instead of
        drawing or setting the scale, it bases all calculations
        on a gnomon height of 1 unit, or a distance of 1 unit
        from the surface of the sundial.

    """

    def __init__(self, *args, **kwargs):
        self.dateline_resolution = 10 # minutes per line segment
        self.hourline_resolution = 4 # days per hour line
        self.latitude = 0
        self.longitude = 0
        self.timezone = None
        self.type_ = FLAT
        self.tip = None
        self.chart_width = 0 # crop the chart to approximately this width
        self.chart_height = 0 # and this height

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

        sun_dec = sun_declination(day_number)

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

            return (shadow[0], shadow[1])
        elif self.type_ == INCLINED:
            angle = rel_solar_hour / 24.0 * math.pi
            # arbitrarily limiting calculations to rays that actually
            # touch the surface.
            if angle > 89 or angle < -89: return None

            # simply use simple trigonometry to calculate ray intercept
            return ( math.tan(angle), 
                     math.tan(sun_dec)/math.cos(angle))

        else: # assume cylindrical
            if rel_solar_hour < -6 or rel_solar_hour > 6:
                return None

            return (rel_solar_hour * math.pi / 24,
                    math.tan(math.radians(sun_dec))/2 )
           
SMALLEST_TIME = 10 # smallest date line segments in minutes
SMALLEST_DATE = 4 # smallest unit of each hour line segment in days

"""
    Notes: there is what appears to be some redundancy of code here.  Each of the
    sundial types requires similar convenience functions.  But the convenience functions
    require local variables defined in these sundial functions, so they are defined
    as nested functions.

    TODO: make one generator handle different types in one code base

"""


def svg_sundial(diameter, sundial_type=None, latitude=None, longitude=None, timezone=None, **kwargs):
    """
        Construct a sundial diagram to place on the inside of a half cylinder.
        Returns an svgwrite object that can be written to file with .saveas(), 
        or converted to a string with .tostring().

        diameter is the diameter of the cylinder in millimetres, or the distance
        from the gnomon to the surface of the sundial.

        longitude is the longitude of the placement of the sundial in decimal
        format.

        timezone is the timezone relative to GMT as an integer. For example,
        MST is -7.  Do not use DST time zones, since the scale on the sundial
        already has a set of numbers for DST.

        If no longitude and timezone are specified, the sundial will assume
        no difference between clock noon and solar noon.
    """

    year = datetime.datetime.now().year

    if not longitude is None and not timezone is None:
        adjustment=(timezone * 15 - longitude)/15
    else:   
        adjustment=0
        
    # convenience closure functions to eliminate a lot of typing. These translate
    # coordinates from hours and sun angle onto the image using the appropriate
    # projection.

    def _sh_cylinder (x, y):
        """
            x is in hours, y is in degrees
    
            scale coordinates from hours and degrees to x and y coords
            based on the intended diameter of the sundial.
        """
        return ((x-adjustment)*width/12,math.tan(math.radians(y))*diameter/2 )
    
    def _sa_cylinder (x,y):
        """
            x is in minutes, y is in degrees
            scale coordinates from minutes and degrees to x and y coords
            based on the intended diameter of the sundial.
        """
        return ((x/60.0 - adjustment)/12.0*width, math.tan(math.radians(y))*diameter/2 )
    
    def _sh_inclined (x, y):
        """
            x is in hours, y is in degrees
    
            scale coordinates from hours and degrees to x and y coords
            based on the intended diameter of the sundial.
        """
        angle = (x-adjustment) / 12.0 * 180
        if angle > 75: angle = 75
        if angle < -75: angle = -75

        l = diameter / math.cos(math.radians(angle))
        return ( math.tan(math.radians(angle))*diameter, math.tan(math.radians(y))*l)

    def _sa_inclined (x,y):
        """
            x is in minutes, y is in degrees
            scale coordinates from minutes and degrees to x and y coords
            based on the intended diameter of the sundial.
        """
        angle = ((x/60.0)-adjustment)/12.0 * 180
        if angle > 75: angle = 75
        if angle < -75: angle = -75

        l = diameter / math.cos(math.radians(angle))
        return ( math.tan(math.radians(angle))*diameter, math.tan(math.radians(y))*l)

    def _sh_flat (x,y):
        """
        def _shadow_vector(time,sunangle):
            # first create a vector angled according to the angle of the sun on x axis
            shadow = np.dot(rotation_matrix([1,0,0],math.radians(sunangle)),[0,0,-1])
            # rotate vector about the y axis for the time (12 hours per 180 degrees)
            shadow = np.dot(rotation_matrix([0,1,0],math.radians((time-adjustment)/12.0*180-180)),shadow)
            # Finally rotate it according to the latitude
            return np.dot(rotation_matrix([1,0,0],math.radians(90-latitude)),shadow)

        s = _shadow_vector(x,y)
        """
        # first create vector angled from the sun straight overhead at 
        # declination specified by y, as if we were at the equator
        shadow = vector.rotate([0,0,-1], y, [1,0,0] )

        # rotate the vector about the y axis, 15 degrees for each hour, where
        # hour 0 is straight overhead (solar noon), but adjust hour for
        # longitude.
        shadow = vector.rotate(shadow, (time-adjustment)/12.0*180-180, [0,1,0])

        # Finally rotate it according to latitude
        shadow = vector.rotate(shadow, latitude, [1,0,0])

        factor = diameter / abs(s[2]) # scale shadow until it touches the ground
        s = s * factor
        return ( s[0], s[1] )

    def _sa_flat (x,y):
        return _sh_flat(x/60,y)
        
    y_offset = 0.5
    if sundial_type == INCLINED:
        print ("inclined.")
        _sh = _sh_inclined
        _sa = _sa_inclined

        width = math.tan(math.radians(75))*diameter*2
        height = math.tan(math.radians(MAX_SUN_DEC))*diameter*3.5
    
    elif sundial_type == FLAT:
        print ("Flat!")
        _sh = _sh_flat
        _sa = _sa_flat

        # TODO, fix this up, calculate exactly where to draw the gnomon
        #width = math.tan(math.radians(75))*diameter*3
        width = 7*diameter
        height = 4*diameter
    
        y_offset = 0.9 # shift scale such that 80% of y is positive
        #height = math.tan(math.radians(MAX_SUN_DEC))*diameter*15

        print (_sh(8,23.5))
        print (_sh(16,23.5))
        print (_sh(8,-23.5))
        print (_sh(16,-23.5))

    else:
        # default is cylindrical
        _sh = _sh_cylinder
        _sa = _sa_cylinder

        width = diameter * math.pi / 2
        height = diameter / 2 * math.tan(math.radians(MAX_SUN_DEC)) * 2

    hw = width / 2
    hh = height / 2
    minx = -hw*1.10
    miny = -(height * y_offset)
    print (miny)
    size = (width*1.25*mm, height*1.25*mm)
    width = width * 1.10
    height = height * 1.25


    # the file won't actually be written here, but we need to supply a file name
    dwg = svgwrite.Drawing('/tmp/sundial.svg', size=size)
    dwg.viewbox(minx=minx, miny=miny, width=width, height=height)

    gridlines = dwg.g(id='gridlines', stroke='black', style='stroke-linecap:square', stroke_width='0.5pt')

    hourlabels = gridlines.add(dwg.g(font_size=width/40, 
                                     font_family='Times New Roman",Georgia,times,Serif',
                                     stroke_width="0.2pt",
                                     ))
    labels = dwg.g(font_size=width/50, font_family='"Times New Roman",Georgia,times,Serif')
    small_labels = dwg.g(font_size=width/70, font_family='"Times New Roman",Georgia,times,Serif')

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
  
    if sundial_type != CYLINDRICAL:
        minhour=-5
        maxhour=7
    else:
        minhour=-6
        maxhour=7

    for h in range(minhour,maxhour):
        gridlines.add(dwg.line(start=_sh(h,-23.45),end=_sh(h,23.45)))
        if h == minhour:
            align='start'
        elif h == maxhour:
            align='end'
        else:
            align='middle'

        hourlabels.add(dwg.text("%d" % (h+12) ,_sh(h,-25),text_anchor=align))
        hourlabels.add(dwg.text("%d" % (h+13) ,_sh(h,27),text_anchor=align))
        #hg.add(dwg.text("%d" % (h+13) ,_sh(h,25),style='text-anchor:middle; dominant-baseline: hanging;'))

        if h == maxhour-1: continue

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
            
    # convenience closure to project the horizontal lines onto the surface
    # according to our type (cylinder, flat, inclined, etc).

    def _horiz_line_at (angle, **kwargs):
        # all kwargs excetp eot_offset passed to the line drawing function

        if 'eot_offset' in kwargs:
            eot_offset = kwargs['eot_offset']
            del kwargs['eot_offset']
        else:
            eot_offset = 0
        if sundial_type == CYLINDRICAL:
            gridlines.add(dwg.line(start=_sh(-6+eot_offset/60,angle), end=_sh(6+eot_offset/60,angle), **kwargs))
        else:
            for h in range(minhour, maxhour-1):
                for m in range(0,60,5):
                    x1 = h+(m+eot_offset)/60.0
                    x2 = h+(m+eot_offset+5)/60.0
                    gridlines.add(dwg.line(start=_sh(x1,angle), end=_sh(x2,angle), **kwargs))




    #use_gridlines = dwg.use(gridlines)

    _horiz_line_at(-23.45)
    _horiz_line_at(-20)
    _horiz_line_at(-10.4)
    _horiz_line_at(0)
    _horiz_line_at(10.6)
    _horiz_line_at(20.1)
    _horiz_line_at(23.45)

    #if sundial_type == CYLINDRICAL:
    #    gridlines.add(dwg.line(start=_sh(-6,-23.45), end=_sh(6,-23.45)))
    #    gridlines.add(dwg.line(start=_sh(-6,-20), end=_sh(6,-20)))
    #    gridlines.add(dwg.line(start=_sh(-6,-10.4), end=_sh(6,-10.4)))
    #    gridlines.add(dwg.line(start=_sh(-6,10.6), end=_sh(6,10.6)))
    #    gridlines.add(dwg.line(start=_sh(-6,20.1), end=_sh(6,20.1)))
    #    gridlines.add(dwg.line(start=_sh(-6,23.45), end=_sh(6,23.45)))
    #    gridlines.add(dwg.line(start=_sh(-6,0), end=_sh(6,0)))
    #else:
    #    for h in range(minhour, maxhour-1):
    #        for m in range(0,60,5):
    #            x1 = h+m/60
    #            x2 = h+(m+5)/60
    #            gridlines.add(dwg.line(start=_sh(x1,-23.45), end=_sh(x2,-23.45)))
    #            gridlines.add(dwg.line(start=_sh(x1,-20), end=_sh(x2,-20)))
    #            gridlines.add(dwg.line(start=_sh(x1,-10.4), end=_sh(x2,-10.4)))
    #            gridlines.add(dwg.line(start=_sh(x1,10.6), end=_sh(x2,10.6)))
    #            gridlines.add(dwg.line(start=_sh(x1,20.1), end=_sh(x2,20.1)))
    #            gridlines.add(dwg.line(start=_sh(x1,23.45), end=_sh(x2,23.45)))
    #            gridlines.add(dwg.line(start=_sh(x1,0), end=_sh(x2,0)))

    gridlines.add(dwg.line(start=_sh(adjustment,23.45), end=_sh(adjustment,29), stroke_width='0.2pt'))
    gridlines.add(dwg.line(start=_sh(adjustment,-23.45), end=_sh(adjustment,-29), stroke_width='0.2pt'))

    analemma = dwg.g(id='analemma',stroke='blue', stroke_width='0.5pt')

    points = []
    for d in xrange(357):
        x = equation_of_time(d)
        y = sun_declination(d)
        points.append( _sa(x,y) )

    analemma_line = dwg.polyline( points, fill='none')
    analemma.add(analemma_line)

    months = analemma.add(dwg.g(stroke='red'))
    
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

        months.add(dwg.circle( _sa(eot,sun), r=1))
        small_labels.add(dwg.text(date, _sa(eot,sun), text_anchor = align))

    dwg.add(gridlines)
    dwg.add(labels)
    dwg.add(small_labels)

    dwg.add(analemma)

    return dwg

def svg_sundial_precision(diameter, which_half=WINTER_SPRING, sundial_typ=None, longitude=None, timezone=None, **kwargs):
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
    
    year = datetime.datetime.now().year

    if which_half:
        # summer and fall
        days= (174,357)
    else:
        # winter and spring
        days = (-9,174)

    mark_every_days = kwargs.get('mark_every_days',None)
    mark_sundays = kwargs.get('mark_sundays',True)
    latitude = kwargs.get('latitude',0)

    if not longitude is None and not timezone is None:
        adjustment=(timezone * 15 - longitude)/15
        hours_adjustment = int(adjustment)
        adjustment = adjustment - hours_adjustment
    else:   
        adjustment=0
        hours_adjustment = 0

    #print (adjustment)

    eot_table = {}
    for d in xrange(-10,377):
        x = equation_of_time(d)
        y = sun_declination(d)
        eot_table[d] = (x,y)
 
    # convenience closure functions to eliminate a lot of typing. These translate
    # coordinates from hours and sun angle onto the image using the appropriate
    # projection.

    def _sh_cylinder (x, y):
        """
            x is in hours, y is in degrees

            Scale coordinates from hours and degrees to x and y coords
            based on the intended diameter of the sundial.
        """
        return ((x-adjustment)*width/12,math.tan(math.radians(y))*diameter/2 )

    def _sh_inclined (x, y):
        """
            x is in hours, y is in degrees
    
            scale coordinates from hours and degrees to x and y coords
            based on the intended diameter of the sundial.
        """
        angle = (x-adjustment) / 12.0 * 180
        if angle > 89: angle = 89
        if angle < -89: angle = -89

        # length of ray that falls through to flat surface
        l = diameter / math.cos(math.radians(angle))

        return ( math.tan(math.radians(angle))*diameter, math.tan(math.radians(y))*l)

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

    # customize things based on projection requested.
    y_offset=0.5
    if sundial_type == INCLINED:
        _sh = _sh_inclined

        width = math.tan(math.radians(60))*diameter*2
        height = math.tan(math.radians(MAX_SUN_DEC))*diameter*3.5

    elif sundial_type == FLAT:
        _sh = _sh_flat

        # TODO, fix this up, calculate exactly where to draw the gnomon
        #width = math.tan(math.radians(75))*diameter*3
        width = 9*diameter
        height = 5*diameter
    
        # todo, this offset needs to be more dynamic, depending on the latitude
        # also for vertical projections we would change this.
        y_offset = 0.1 # shift scale such that 80% of y is positive
        #y_offset = 0.1 # shift scale such that 80% of y is positive to flip chart
        #height = math.tan(math.radians(MAX_SUN_DEC))*diameter*15

        if tip: center_hour = 0 + tip[1]/15
        else: center_hour = 0
        top = _sh(center_hour,-23.45)
        bottom = _sh(center_hour,23.45)

        middle = (top[1]+bottom[1])/2


        print (bottom, middle, top, height)
        a = (bottom[1] - top[1]) / diameter
        b = a / math.tan(math.radians(23.45))
        print ('a,b is ', a,b)

        y_offset =  0.5 - (middle/height)

        #y_offset = 0.9
        print (y_offset)

        
        v = (0,0,-1)
        v = vector.rotate(v,latitude,vector.ROTATE_X)

        if tip: 
            v = vector.rotate(v, 90-tip[0], vector.ROTATE_X)
            v = vector.rotate(v, tip[1], vector.ROTATE_Y)

        rotx = math.acos(v[2]) * 180 / math.pi
        roty = math.acos(v[0]) * 180 / math.pi - 90
        # need to rotz too.
        
        print (rotx, roty)
        
        # retrieve a dateline generator function, primed
        # with out latitude, tilt, gnomon distance, etc
        dateline_func = dateline.get_function(rotx, roty, diameter)
        print (dateline_func(0,23.45))
        print (_sh(0,23.45))
        print (_sh(0,-23.45))


    else:
        # default is cylindrical
        _sh = _sh_cylinder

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

    size = (width*1.10*mm, height*1.25*mm)
    width = width * 1.10
    height = height * 1.25


    dwg = svgwrite.Drawing('/tmp/sundial.svg', size=size)
    dwg.viewbox(minx=minx,miny=miny,width=width,height=height)

    gridlines = dwg.g(id='gridlines', stroke='black', style='stroke-linecap:square', stroke_width='0.5pt')

    hourlabels = gridlines.add(dwg.g(font_size=width/12.0/6.0, 
                                     font_family='Arial,sans serif',
                                     font_weight='bold',
                                     ))
                                     #stroke_width='0.2pt'
    labels = dwg.g(font_size=width/12.0/6.0, font_family='"Times New Roman",Georgia,times,Serif')
    small_labels = dwg.g(font_size=width/12.0/8.0, font_family='"Times New Roman",Georgia,times,Serif')

    """
    labels.add(dwg.text('DST', _sh(-1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(1.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(-3.5, 27), text_anchor='middle'))
    labels.add(dwg.text('DST', _sh(3.5, 27), text_anchor='middle'))
    """

    if sundial_type != CYLINDRICAL:
        minhour=0
        maxhour=0
        find_hours_flag = True
    else:
        minhour=-6
        maxhour=7


    # convenience closure function to project the horizontal lines onto the surface
    # according to our type (cylinder, flat, inclined, etc).

    def _horiz_line_at (angle, **kwargs):

        """
        # figure out hyperbola equation:

        center_hour = tip[1] if tip else 0
        p1 = _sh(center_hour,angle)
        p2 = _sh(center_hour,-angle)

        a = float(p1[1] - p2[1])/2
        b = a / math.tan(math.radians(angle))

        print ('a,b is ', a, b, p1[1], p2[1])

        if angle > 0:
            print (math.sqrt(a**2 + 0**2/b**2 * a**2)+middle)
        else:
            print (-math.sqrt(a**2 + 0**2/b**2 * a**2)+middle)
            

        points = []
        for x in xrange(int(minx),int(maxx), 10):
            y = math.sqrt(a**2 + x**2/b**2 * a**2)
            if angle < 0: y = -y
            points.append((x,y+middle))

        """
        # all kwargs excetp eot_offset passed to the line drawing function

        if 'eot_offset' in kwargs:
            eot_offset = kwargs['eot_offset']
            del kwargs['eot_offset']
        else:
            eot_offset = 0

        #gridlines.add(dwg.polyline(points, fill = 'none', stroke='red'))

        if sundial_type == CYLINDRICAL:
            gridlines.add(dwg.line(start=_sh(-6+eot_offset/60,angle), end=_sh(6+eot_offset/60,angle), **kwargs))
        else:
            points = []
            for x in xrange(int(minx), int(maxx),10):
                y = dateline_func(x, angle)
                if y == None:
                    pass
                    #print ("None: %d, %f" % (x,angle,))
                else:
                    points.append((x,y))
            gridlines.add(dwg.polyline(points, fill = 'none', stroke='red'))
            
            #print (diameter)

            if find_hours_flag:
                new_min = minhour
                new_max = maxhour

                _minhour = -12
                _maxhour = 12
            else:
                _minhour = minhour
                _maxhour = maxhour

            points = []
            for h in range(_minhour*60, _maxhour*60, SMALLEST_TIME):
                x1 = (h + eot_offset) /  60.0
                x2 = (h + eot_offset + 5) / 60.0
                    
                point = _sh(x1,angle)
                #end = _sh(x2,angle)
                if point:
                    if point[0] < minx or point[0] > maxx:
                        if points:
                            gridlines.add(dwg.polyline(points, fill = 'none', **kwargs))
                            points = []
                        continue
                    points.append(point)

                    if find_hours_flag:
                        if (h/60.0) > new_max: new_max = int(h/60)
                        if (h/60.0) < new_min: new_min = int(h/60)
            if points:
                gridlines.add(dwg.polyline(points, fill = 'none', **kwargs))
            if find_hours_flag:
                return (new_min, new_max)


    # top and bottom, probably not needed at all.
    minhour, maxhour = _horiz_line_at(-23.45, eot_offset=equation_of_time(days[1]), stroke_width='0.1pt')
    minhour, maxhour = _horiz_line_at(23.45, eot_offset=equation_of_time(days[0]), stroke_width='0.1pt')
    find_hours_flag = False
    maxhour += 1
    #print (minhour, maxhour)


    # place line-up marks so the cylinder's rotation can compensate
    # for the difference between solar noon and clock noon.
    if sundial_type == CYLINDRICAL:
        gridlines.add(dwg.line(start=_sh(adjustment,23.45), end=_sh(adjustment,29), stroke_width='0.2pt'))
        gridlines.add(dwg.line(start=_sh(adjustment,-23.45), end=_sh(adjustment,-29), stroke_width='0.2pt'))
        # Other charts have this compensation built in

    if sundial_type == FLAT:
        # mark the place and length of the gnomon
        gridlines.add(dwg.line(start=(-width/50,0),end=(width/50,0), stroke_width='0.2pt'))
        gridlines.add(dwg.line(start=(0,0),end=(0,diameter), stroke_width='0.2pt'))

    # mark off special days, like the beginning of a month, sundays, or
    # an arbitrary grid of days.
    for d in xrange(*days):
        eot = equation_of_time(d)
        sun = sun_declination(d)
        
        if d == 0: continue
        if d<1:
            date = datetime.datetime.strptime("%d %d" % (year-1,d+366), '%Y %j', )
        else:
            date = datetime.datetime.strptime("%d %d" % (year,d), '%Y %j', )

        #print (date, minhour, maxhour)
        day_of_month = int(date.strftime('%d'))
        day_of_week = int(date.strftime('%w'))

        if day_of_month == 1:
            # mark the first day of the year
            _horiz_line_at(sun,eot_offset=eot)

            if which_half:
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(-2.5+ adjustment + eot/60.0,sun-.5)))
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(2.5 + adjustment + eot/60.0,sun-.5)))
            else:
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(-2.5 + adjustment + eot/60.0,sun+1.5)))
                small_labels.add(dwg.text(date.strftime('%b'), 
                                          _sh(2.5 + adjustment + eot/60.0,sun+1.5)))
        elif mark_sundays and day_of_week == 0:
            # mark the sundays
            _horiz_line_at(sun,eot_offset=eot,stroke_width="0.1pt",stroke="blue")
        elif mark_every_days and (d % mark_every_days) == 0:
            # mark every mark_every_days number of days with a line.
            # for big charts you can mark each day.
            _horiz_line_at(sun,eot_offset=eot,stroke_width="0.1pt")

    # TODO, what if minhour or maxhour wraps around (say for doing a sundial
    # that reports time in another time zone.  Correct for this.

    # start in the center of the chart and go out in either direction.  In other words,
    # the hour mark 12 + adjustment is center?
   
    for h in range(minhour,maxhour):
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
            hourlabels.add(dwg.text("%d" % (hour), hourlabel_pos, text_anchor="middle"))


        hourlabel_pos = _sh(h-adjustment,27)
        if hourlabel_pos: 
            hour = (h + 13 + hours_adjustment) % 24
            if hour == 0: hour = 24
            if not time24 and hour > 12: hour -= 12
            hourlabels.add(dwg.text("%d" % (hour), hourlabel_pos, text_anchor="middle"))

        # calculate the hour lines, adjusted for the equation of time.
        points = []
        for d in xrange(days[0], days[1], SMALLEST_DATE):
            if d == 0: continue # not sure if this is correct, but 0 overlaps with 366
            (x,y) = eot_table[d]

            x = h + x/60.0
            point = _sh(x - adjustment ,y)
            if not point or point[0] < minx or point[0]>maxx or \
               point[1] < miny or point[1]>maxy:
                #print ("skipping: ", x-adjustment, y)
                continue

            points.append( point )

        if points:
            gridlines.add(dwg.polyline( points, fill='none'))

        #break

        if h == maxhour-1: continue

        # mark off the 15 minute intervals between hours
        for m in range(15,60,15):
            points = []
            for d in xrange(days[0], days[1], SMALLEST_DATE):
                (x,y) = eot_table[d]
                x = h-adjustment + m/60.0 + x/60.0
                point = _sh(x,y)
                if not point or point[0] < minx or point[0]>maxx or \
                   point[1] < miny or point[1]>maxy:
                    continue

                points.append( point )

            if points:
                gridlines.add(dwg.polyline(points, fill='none',
                                           stroke_width='0.1pt'))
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

