import math
import numpy
import copy
"""
    Utility module to do vector rotations, used to calculate
    shadow location based on the sun's rays in the sundial
"""

ROTATE_X = numpy.array([1,0,0], dtype=numpy.float64, copy=False)
ROTATE_Y = numpy.array([0,1,0], dtype=numpy.float64, copy=False)

cache_x = {}
cache_y = {}

def rotation_matrix(direction, angle):
    sina = math.sin(angle)
    cosa = math.cos(angle)
    # assume direction is normalized unit vector already
    
    # to speed up the drawing, we cache these matrices
    if direction is ROTATE_X and angle in cache_x:
        return cache_x[angle]
    if direction is ROTATE_Y and angle in cache_y:
        return cache_y[angle]

    # copy the vector because we want to preserve the identities
    # of ROTATE_X and ROTATE_Y and this code would modify those
    # arrays.

    #_direction = numpy.empty_like(direction)
    #_direction[:] = direction
    #numpy.copyto(_direction, direction)

    #_direction = copy.copy(direction) # necessary?

    # This seems fastest
    _direction = numpy.array(direction)

    R = numpy.diag([cosa, cosa, cosa])
    R += numpy.outer(_direction, _direction) * (1.0 - cosa)
    _direction *= sina
    R += numpy.array([[ 0.0,         -_direction[2],  _direction[1]],
                      [ _direction[2], 0.0,          -_direction[0]],
                      [-_direction[1], _direction[0],  0.0]])

    # cache matrix for future use
    # for some reason caching the opposite rotation here also does
    # not speed things up.
    if direction is ROTATE_X:
        cache_x[angle] = R
        cache_x[-angle] = numpy.array(R)
        cache_x[-angle][1][2] = -cache_x[-angle][1][2]
        cache_x[-angle][2][1] = -cache_x[-angle][2][1]
    if direction is ROTATE_Y:
        cache_y[angle] = R
        cache_y[-angle] = numpy.array(R)
        cache_y[-angle][0][2] = -cache_y[-angle][0][2]
        cache_y[-angle][2][0] = -cache_y[-angle][2][0]
    return R

def rotate(vector, angle, rotation):
    """
        @type  vector: tuple or list of 3 numbers
        @param vector: a 3-d vector, possibly non-normalized

        @type  angle: number
        @param angle: rotation angle in degrees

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
