import math

EPSILON=0.00001

def distance2(point1, point2):
    return (point1[0] - point2[0])**2 + (point1[1] - point2[1])**2


def trim_radius(start, end, center, radius):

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
        # special case, vertical line, manually trim it on the
        # y axis.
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

    return ((nx, nx*m+n))

def clip_paths_to_circle(paths, center, radius):
    """
        Takes a list of points defining a path, and clips it into 
        one or more line segments such that anything beyond the
        circle defined by center and radius is clipped. Returns the
        new line segments.

        TODO: make it take a list of paths

        @type  path: list of tuples
        @param path: line segment, composed of 2-D tuples



    """
    
    new_paths = []
    for path in paths:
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
                last = trim_radius(last, point, center, radius)

                new_path = []
                #if last is None: print ("one")
                new_path.append(last)
                last = point

            elif point_distance > radius:
                # leaving the circle.
                trimmed_point = trim_radius(last, point, center, radius)
    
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
    print (trim_radius((-10,10),(-15,20),(1,1),400))
    print (trim_radius((-15,20),(-10,10),(1,1),400))
    print (trim_radius((-10,-10),(-15,-20),(1,1),400))
    print (trim_radius((10,10),(15,20),(1,1),400))
    print (trim_radius((10,-10),(15,-20),(0,0),400))
    print (trim_radius((10,0),(25,0),(0,0),400))
    print (trim_radius((-10,0),(-25,0),(0,0),400))
    print (trim_radius((0,10),(0,25),(0,0),400))
    print (trim_radius((0,-10),(0,-25),(0,0),400))
    print (trim_radius((-10,10),(10,10),(0,0),400))
    print (trim_radius((-30,10),(-20,10),(0,0),400))
