import math

EPSILON=0.00001

def distance2(point1, point2):
    return (point1[0] - point2[0])**2 + (point1[1] - point2[1])**2


def trim_radius(start, end, center, radius):
    if not radius:
        return (start, end)

    end_distance = distance2(center, end)
    start_distance = distance2(center, start)

    if abs(start_distance - radius) < EPSILON and end_distance > radius:
        return (start, None)
        # start value is already pretty much on the line, end value is past it
    elif start_distance > radius and abs(end_distance - radius) < EPSILON:
        # start value is outside, end value is on the line
        return (None, end)
    elif start_distance > radius and end_distance > radius:
        # Neither start nor end are within the radius
        return (None, end)
    elif radius - start_distance >= 0 and radius - end_distance >= 0:
        # Both are within the radius
        return (start, end)

    # either start or end is outside the radius, the other is inside

    #TODO: optimize this math a bit, eliminate these temporary
    # variables maybe.
    cx = center[0]
    cy = center[1]
    x1 = start[0]
    y1 = start[1]
    x2 = end[0]
    y2 = end[1]
    r = radius
    
    dy = y2-y1
    dx = x2-x1

    if abs(dx) < EPSILON:
        #special case this, vertical line, manually trim it
        if y2 > cy + math.sqrt(radius):
            y2 = cy + math.sqrt(radius)
        elif y2 < cy - math.sqrt(radius):
            y2 = cy - math.sqrt(radius)
        elif x1 > cy + math.sqrt(radius):
            y1 = cy + math.sqrt(radius)
        elif x1 < cy - math.sqrt(radius):
            y1 = cy - math.sqrt(radius)

        return ((x1,y1),(x2,y2))
        
    m = float(dy)/float(dx)
    n = -x2 * m + y2
    m2 = m**2

    if x1<cx or x2<cx: sign = -1
    else:              sign = 1

    nx = (cx + cy*m + m2 * x1 - m * y1 + sign *
          math.sqrt(-cx**2*m2 + 2*cx*cy*m + 2*cx*m2*x1 - 2*cx*m*y1 - cy**2 -
               2 *cy*m*x1 + 2*cy*y1 +m2*r - m2*x1**2 + 2*m*x1*y1 + r - y1**2) ) \
           / \
         (1+m2)

    #print nx, nx*m+n

    new_distance = distance2(center, (nx,nx*m+n))
    #print (radius, new_distance)

    if start_distance > radius:
        # entering
        return ((nx,nx*m+n),end)
    else:
        # leaving
        return (start,(nx, nx*m+n))

def clip_path_to_circle(path, center, radius):
    """

        @type  path: list of tuples
        @param path: line segment, composed of 2-D tuples



    """
    
    new_paths = []
    new_path = []
    last = None

    for point in path:
        if last is None:
            last = point
            continue
        
        last_distance = distance2(last, center)
        point_distance = distance2(point, center)

        if last_distance > radius and point_distance > radius:
            # should already be outside the circle
            continue
        
        if last_distance > radius:
            # entering the circle
            last, _ = trim_radius(last, point, center, radius)

            new_path = []
            #if last is None: print ("one")
            new_path.append(last)
            last = point

        elif point_distance > radius:
            # leaving the circle.
            last, trimmed_point = trim_radius(last, point, center, radius)

            #if last is None: print ("two")
            new_path.append(last)
            new_path.append(trimmed_point)

            last = point
            new_paths.append(new_path)
            new_path = []

        else:
            #if last is None: print ("three")
            new_path.append(last)
            last = point

    if new_path: new_paths.append(new_path)

    return new_paths
        

if __name__ == "__main__":
    print trim_radius((-10,10),(-15,20),(1,1),400)
    print trim_radius((-15,20),(-10,10),(1,1),400)
    print trim_radius((-10,-10),(-15,-20),(1,1),400)
    print trim_radius((10,10),(15,20),(1,1),400)
    print trim_radius((10,-10),(15,-20),(0,0),400)
    print trim_radius((10,0),(25,0),(0,0),400)
    print trim_radius((-10,0),(-25,0),(0,0),400)
    print trim_radius((0,10),(0,25),(0,0),400)
    print trim_radius((0,-10),(0,-25),(0,0),400)
    print trim_radius((-10,10),(10,10),(0,0),400)
    print trim_radius((-30,10),(-20,10),(0,0),400)
