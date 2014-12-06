import numpy as np
import math

def rotation_matrix(axis, theta):
    """
    Return the rotation matrix associated with counterclockwise rotation about
    the given axis by theta radians.
    """
    axis = np.asarray(axis)
    theta = np.asarray(theta)
    axis = axis/math.sqrt(np.dot(axis, axis))
    a = math.cos(theta/2)
    b, c, d = -axis*math.sin(theta/2)
    aa, bb, cc, dd = a*a, b*b, c*c, d*d
    bc, ad, ac, ab, bd, cd = b*c, a*d, a*c, a*b, b*d, c*d
    return np.array([[aa+bb-cc-dd, 2*(bc+ad), 2*(bd-ac)],
                     [2*(bc-ad), aa+cc-bb-dd, 2*(cd+ab)],
                     [2*(bd+ac), 2*(cd-ab), aa+dd-bb-cc]])

if __name__ == '__main__':
    latitude = np.dot(rotation_matrix([1,0,0],math.radians(90-49.7)),[0,0,-1])
    #print latitude
    latitude=49.7
    length = 10

    def shadow_vector(sunangle,time):
        # rotate straight down vector on x axis to the sun angle
        #print sunangle
        sunangle_vector = np.dot(rotation_matrix([1,0,0],math.radians(sunangle)),[0,0,-1])
        #print "   ",sunangle_vector
        # rotate around y axis to the angle representing the correct time
        time_vector = np.dot(rotation_matrix([0,-1,0],math.radians(time/12.0*180-180)),sunangle_vector)
        #print "   ",time_vector
        # rotate final vector about the x axis by the latitude
        time_vector = np.dot(rotation_matrix([1,0,0],math.radians(90-latitude)),time_vector)
        #print "   ",time_vector
        return time_vector
    def convert(sunangle,time,axis=2):
        #factor = length/abs(time_vector[2])
        s = shadow_vector(sunangle,time)
        factor = length/abs(s[axis])
        return factor * s

        

    print (convert(0,8))
    print (convert(0,16))
    print (convert(23.4,8))
    print (convert(23.4,16))
    print (convert(-23.4,8))
    print (convert(-23.4,16))
    print (convert(23.4,12))
    print (convert(0,12))
    print (convert(-23.4,12))

