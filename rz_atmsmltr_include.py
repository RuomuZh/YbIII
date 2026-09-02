#import libraries and init functions

import sys
import numpy as np
import matplotlib.pyplot as plt
import magpylib as magpy

from scipy.spatial.transform import Rotation as R

from atomsmltr.environment import PlaneWaveLaserBeam
from atomsmltr.environment import GaussianLaserBeam
from atomsmltr.environment import ConstantForce
from atomsmltr.atoms import Ytterbium
from atomsmltr.simulation import Configuration, RK4
from atomsmltr.environment import (
    Vertical,
    Horizontal,
    CircularLeft,
    CircularRight,
    Linear,
    Vector,
)
from atomsmltr.environment.fields.magnetic.magpylib import MagpylibWrapper

def mot3d_coil(I=35, config="AH", plot_obj=False, turns = 1, windings = 1, coil_spacing = 0, coil_diameter = 2 * 2.15 * 0.0254, error = 0):

    if config=="H":
        curr_up = -I
        curr_down = -I
    else:
        if config=="AH":
            curr_up = I
            curr_down = -I
        else:
            raise ValueError("Invalid 3D MOT Coil Configuration")

    # Turns
    T = turns # 3 
    # Windings
    W = windings #2

    # Spacing between windings
    s = coil_spacing #1.37 * 0.001 # in mm 

    # Diameter
    # d - Inner diameter
    d =  coil_diameter #2.15 inch single coil RADIUS #66.167 * 0.001 # in mm       #  

    # Error
    e = 0 # in mm

    # Position of coils
    z_1 = d/4# #for anti helmholtz configuration #17.78 * 0.001 + e 
    z_2 = -z_1

    coil = magpy.Collection()

    # Note: Unlike the cavity coil function, the 3D MOT function starts populating turns from the bottom of the top coil, and the top of the bottom coil.

    for i in range(0, T):
        for n in range(W):

            # Upper Coils
            winding1 = magpy.current.Circle(
                current = curr_up,
                diameter = d + (2*n + 1) * s,
                position = (0, 0, z_1 + i*s),
            )

            coil.add(winding1)

            # Lower Coils
            winding2 = magpy.current.Circle(
                current = curr_down,
                diameter = d + (2*n + 1) * s,
                position = (0, 0, z_2 - i*s),
            )

            coil.add(winding2)

    if plot_obj:
        coil.show(backend='plotly')

    return coil

def PlotAxialBField(magFieldList, plotRange = np.linspace(-0.1, 0.1, 1000)):
    fig, ax = plt.subplots(1,3)
    title = ['x', 'y', 'z']
    for i in range(0,3):
        r = np.zeros((plotRange.size, 3), dtype=float)
        r[:,i] = plotRange

        for j, magField in enumerate(magFieldList):
            if j == 0 :
                B = magField.get_value(r)
            else:
                B += magField.get_value(r)
        B = B * 1e4 #atmsmltr gives values in Tesla, convert to Gauss
        Bx, By, Bz = B.T

        ax[i].plot(plotRange, Bx, label = "Bx")
        ax[i].plot(plotRange, By, label = "By")
        ax[i].plot(plotRange, Bz, label = "Bz")
        ax[i].legend()
        
        ax[i].set_title(f"B field along {title[i]} axis",fontsize = 18)
        ax[i].set_xlabel("distance (m)",fontsize = 18)
        ax[i].set_ylabel("B (G)",fontsize = 18)
    plt.show()

def PlotAxialBFieldGradient(magFieldList, plotRange = np.linspace(-0.1, 0.1, 1000)):
    fig, ax = plt.subplots(1,3)
    title = ['x', 'y', 'z']
    for i in range(0,3):
        r = np.zeros((plotRange.size, 3), dtype=float)
        r[:,i] = plotRange

        for j, magField in enumerate(magFieldList):
            if j == 0 :
                B = magField.get_value(r)
            else:
                B += magField.get_value(r)

        Bx, By, Bz = B.T
        dr = (plotRange[1] - plotRange[0]) 

        #direct differentiation gives T/m, which is 100 G/cm, so multiply by 100 and then plot
        ax[i].plot(plotRange[1:] , 100 * np.diff(Bx, 1)/dr, label = "Bx")
        ax[i].plot(plotRange[1:], 100 * np.diff(By, 1)/dr, label = "By")
        ax[i].plot(plotRange[1:], 100 * np.diff(Bz, 1)/dr, label = "Bz")
        ax[i].legend()
        ax[i].set_title(f"B field gradient along {title[i]} axis",fontsize = 18)
        ax[i].set_xlabel("distance (m)",fontsize = 18)
        ax[i].set_ylabel("B (G/cm)",fontsize = 18)
    plt.show()

def PlotSetup(config):
    #Visulaize Setup as defined by config 

    
    #Plot all B fields
    magnets = []
    for magnet in config.list_magnetic_fields():
        magnets.append(config.get_magnetic_field_copy(magnet).magpy_object)

    if len(magnets) != 0:
        magpy.show(magnets, backend= 'matplotlib')
        ax = plt.gca()
    else:
        fig, ax = plt.subplots(1,1)

    #Plot all lasers
    for beam in config.list_lasers():
        config.get_laser_copy(beam).plot3D(ax, color = "green")

    ax.set_xlabel("x (m)" ,fontsize = 18)
    ax.set_ylabel("y (m)" ,fontsize = 18)
    ax.set_zlabel("z (m)" ,fontsize = 18)
    plt.show()   