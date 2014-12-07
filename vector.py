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

def unit_vector(data, axis=None, out=None):
    """Return ndarray normalized by length, i.e. Euclidean norm, along axis.
    """
    if out is None:
        data = numpy.array(data, dtype=numpy.float64, copy=True)
        if data.ndim == 1:
            data /= math.sqrt(numpy.dot(data, data))
            return data
    else:
        if out is not data:
            out[:] = numpy.array(data, copy=False)
        data = out
    length = numpy.atleast_1d(numpy.sum(data*data, axis))
    numpy.sqrt(length, length)
    if axis is not None:
        length = numpy.expand_dims(length, axis)
    data /= length
    if out is None:
        return data


def rotation_matrix(direction, angle):
    sina = math.sin(angle)
    cosa = math.cos(angle)
    # assume direction is normalized unit vector already
    
    # to speed up the drawing, we cache these matrices
    if direction is ROTATE_X and angle in cache_x:
        return cache_x[angle]
    if direction is ROTATE_Y and angle in cache_y:
        return cache_y[angle]

    _direction = copy.copy(direction) # necessary?
    R = numpy.diag([cosa, cosa, cosa])
    R += numpy.outer(_direction, _direction) * (1.0 - cosa)
    _direction *= sina
    R += numpy.array([[ 0.0,         -_direction[2],  _direction[1]],
                      [ _direction[2], 0.0,          -_direction[0]],
                      [-_direction[1], _direction[0],  0.0]])

    # cache matrix for future use
    if direction is ROTATE_X:
        cache_x[angle] = R
    if direction is ROTATE_Y:
        cache_y[angle] = R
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
    

