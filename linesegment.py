import math

def distance2(point1, point2):
    return (point1[0] - point2[0])**2 + (point1[1] - point2[1])**2


def trim_radius(start, end, center, radius):
    start_distance = distance2(center, start)
    end_distance = distance2(center, end)

    if start_distance > radius and end_distance > radius:
        return (None, None)
    elif start_distance <= radius and end_distance <= radius:
        return (start, end)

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

    if abs(dx) < 0.00001:
        #special case this
        if y2 > cy + math.sqrt(radius):
            y2 = cy + math.sqrt(radius)
        elif y2 < cy - math.sqrt(radius):
            y2 = cy - math.sqrt(radius)
        elif x1 > cy + math.sqrt(radius):
            y1 = cy + math.sqrt(radius)
        elif x1 < cy - math.sqrt(radius):
            y1 = cy - math.sqrt(radius)

        #print ((x1,y1),(x2,y2))
        return ((x1,y1),(x2,y2))
        
    m = float(dy)/float(dx)
    n = -x2 * m + y2

    if x1<cx or x2<cx: sign = -1
    else:              sign = 1

    nx = (cx + cy*m + m**2 * x1 - m * y1 + sign *
          math.sqrt(-cx**2*m**2 + 2*cx*cy*m + 2*cx*m**2*x1 - 2*cx*m*y1 - cy**2 -
               2 *cy*m*x1 + 2*cy*y1 +m**2*r - m**2*x1**2 + 2*m*x1*y1 + r - y1**2) ) \
           / \
         (1+m**2)

    #print nx, nx*m+n

    if start_distance > radius:
        return ((nx,nx*m+n),end)
    else:
        return (start,(nx, nx*m+n))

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
