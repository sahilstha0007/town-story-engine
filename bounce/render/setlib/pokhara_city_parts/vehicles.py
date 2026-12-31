"""Parked vehicles and animals."""
from sets import Batch, mat
from streetkit import scooter, bicycle
import pokhara_props


def build(k):
    PM = k["PM"]
    Bk = Batch("pct_kit_vehicles")
    dark = mat("pct_veh_dark", "#222228", 0.8)
    # short row parked on the shop-side kerb between pedestrians (streets/shop/lane readable)
    bicycle(Bk, -10.6, -8.5, 0, mat("pct_bikef", "#2e6b8a", 0.5), dark=dark)
    scooter(Bk, -8.4, -8.45, 12, mat("pct_scootb", "#c93a32", 0.5), dark=dark)
    scooter(Bk, -5.0, -8.3, 78, mat("pct_scoota", "#d9a441", 0.5), dark=dark)
    scooter(Bk, 4.9, -8.0, -16, mat("pct_scootc", "#2f7f8f", 0.5), dark=dark)
    # dogs: sitting dog (camera side) plus two standing dogs at the shopfront kerb
    pokhara_props.street_dog(Bk, PM, 5, 7.6, 0, pose="sit", seed=3)
    pokhara_props.street_dog(Bk, PM, -6.8, -8.2, 0, yaw=30, pose="stand", seed=7)
    pokhara_props.street_dog(Bk, PM, -20.3, -8.35, 0, yaw=35, pose="stand", seed=9)
    # cow on the wider right-hand kerb, clear of the tree at (-19.3, -9.5)
    pokhara_props.cow_v2(Bk, PM, -21.8, -8.6, 0, yaw=155, pose="stand", variant="white", seed=4)
    Bk.build()
