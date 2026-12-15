from app.services.geo import distance_m

def test_same_point_distance_is_zero():
    assert distance_m(12.9,77.6,12.9,77.6) == 0

def test_distance_is_positive():
    assert distance_m(12.9,77.6,12.91,77.6) > 0
