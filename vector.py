import math
import numpy
import copy
"""
    Utility module to do vector rotations, used to calculate
    shadow location based on the sun's rays in the sundial
"""

ROTATE_X = numpy.array([1,0,0], dtype=numpy.float64, copy=False)
ROTATE_Y = numpy.array([0,1,0], dtype=numpy.float64, copy=False)
ROTATE_Z = numpy.array([0,0,1], dtype=numpy.float64, copy=False)

cache_x = {}
cache_y = {}
cache_z = {}

def rotation_matrix(direction, angle):
    """
        @type  direction: list or tuple
        @param direction: one of ROTATE_X, ROTATE_Y, or ROTATE_Z
                          Specifies the axis of rotation

        @type  angle: number
        @param angle: rotation angle in radians

        @rtype : numpy.array
        @return: rotation matrix for specified axis and angle

    """
    #sina = math.sin(angle)
    #cosa = math.cos(angle)
    # assume direction is normalized unit vector already
    
    # to speed up the drawing, we cache these matrices
    if direction is ROTATE_X and angle in cache_x:
        return cache_x[angle]
    if direction is ROTATE_Y and angle in cache_y:
        return cache_y[angle]
    if direction is ROTATE_Z and angle in cache_z:
        return cache_z[angle]

    # copy the vector because we want to preserve the identities
    # of ROTATE_X and ROTATE_Y and this code would modify those
    # arrays.

    #_direction = numpy.empty_like(direction)
    #_direction[:] = direction
    #numpy.copyto(_direction, direction)

    #_direction = copy.copy(direction) # necessary?

    """
    # This seems fastest
    _direction = numpy.array(direction)

    R = numpy.diag([cosa, cosa, cosa])
    R += numpy.outer(_direction, _direction) * (1.0 - cosa)
    _direction *= sina
    R += numpy.array([[ 0.0,         -_direction[2],  _direction[1]],
                      [ _direction[2], 0.0,          -_direction[0]],
                      [-_direction[1], _direction[0],  0.0]])
    """
    axis = numpy.array(direction)
    nangle = numpy.array(angle)
    a = math.cos(nangle/2.0)
    b,c,d = -axis * math.sin(nangle/2.0)
    aa,bb,cc,dd = a*a, b*b, c*c, d*d
    bc,ad,ac,ab,bd,cd = b*c, a*d, a*c, a*b, b*d, c*d
    
    R = numpy.array([[aa+bb-cc-dd, 2*(bc+ad), 2*(bd-ac)],
                     [2*(bc-ad), aa+cc-bb-dd, 2*(cd+ab)],
                     [2*(bd+ac), 2*(cd-ab), aa+dd-bb-cc]])

    # cache matrix for future use
    # for some reason caching the opposite rotation here also does
    # not speed things up.
    if direction is ROTATE_X:
        cache_x[angle] = R
        #cache_x[-angle] = numpy.array(R)
        #cache_x[-angle][1][2] = -cache_x[-angle][1][2]
        #cache_x[-angle][2][1] = -cache_x[-angle][2][1]
    elif direction is ROTATE_Y:
        cache_y[angle] = R
        #cache_y[-angle] = numpy.array(R)
        #cache_y[-angle][0][2] = -cache_y[-angle][0][2]
        #cache_y[-angle][2][0] = -cache_y[-angle][2][0]
    elif direction is ROTATE_Z:
        cache_z[angle] = R

    return R

def rotate(vector, angle, rotation):
    """
        @type  vector: tuple or list of 3 numbers
        @param vector: a 3-d vector, possibly non-normalized

        @type  angle: number
        @param angle: rotation angle in DEGREES

        @type  rotation: tuple of 3 numbers
        @param rotation: 3-d vector defining the rotation

        @rtype : tuple of 3 numbers
        @rparam: the rotated vector
    """

    # numpy/brute force version
    rotation = rotation_matrix(rotation,math.radians(angle))
    return numpy.dot(rotation,vector)
    

if __name__ == "__main__":
    a = rotation_matrix(ROTATE_X,-30)

    print (a)
    a[1][2] = -a[1][2]
    a[2][1] = -a[2][1]
    print (a)
    print (rotation_matrix(ROTATE_X,30))
    print ('---------')
    b = rotation_matrix(ROTATE_Y,-30)
    print (b)
    b[0][2] = -b[0][2]
    b[2][0] = -b[2][0]
    print (b)
    print (rotation_matrix(ROTATE_Y,30))
    print ('---------')
    print (rotate([1,0,0],90,ROTATE_Z))
    print ('rotate')
    a = rotate([1,0,0],90,ROTATE_X)
    print (a)
    a = rotate(a,90,ROTATE_Y)
    print (a)
    a = rotate(a,90,ROTATE_Z)
    print (a)

    a = rotation_matrix(ROTATE_X, math.radians(90))
    print (numpy.dot(a,[1,0,0]))
    a = a * rotation_matrix(ROTATE_Y, math.radians(90))
    print (numpy.dot(a,[1,0,0]))
    a = a * rotation_matrix(ROTATE_Z, math.radians(90))
    print (numpy.dot(a,[1,0,0]))
