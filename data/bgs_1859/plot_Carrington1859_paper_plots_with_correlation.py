# -*- coding: utf-8 -*-
"""
Created on Mon Feb  6 22:21:35 2023

@author: ciar, eliot eaton and ewelina florczak

British Geological Survey

This plots Declination, Horiztonal(H) and Vertical (Z) minute values extracted from the BGS
magnetograms of the August 25 to Sep 5 1859 storms. 
The data has also been  checked against the spot values from GRW and the digitised version 
of the Bartels (1937) and Stewart (1861) papers as derived by Hisashi Hayakawa and his student. 

These plots are used in the paper in Royal Met Soc Geoscience Data Journal. 

"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime as dt
from datetime import datetime, timedelta
import os


def grid_plot(ax):
    """ Given axis, plots grids"""
    # ax.xaxis.set_major_locator(dt.datetime.HourLocator(interval = 12))
    # ax.xaxis.set_minor_locator(dt.datetime.HourLocator(interval = 3))
    ax.grid(True)
    ax.grid(b=True, which='major', c='k', ls='-', alpha=0.3)
    ax.minorticks_on()
    ax.grid(b=True, which='minor', c='k', ls='-', alpha=0.1)
    ax.ticklabel_format(axis='y', style='sci', scilimits=None,
                        useOffset=False, useLocale=None, useMathText=None)
    return

def plot_D_comp(GRW_D_df, GRW_df):

    fig, ax = plt.subplots(nrows=3, ncols=1, sharey=False,
                           sharex=True, figsize=(15, 5))
    ax[0].plot(GRW_D_df['Dec'], 'mx', linewidth=2, label='GRW_D')
    ax[1].plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2)
    ax[2].plot(GRW_D_df['Dec'], 'mx', linewidth=2, label='GRW_D')
    ax[2].plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2)
    ax[0].set_title('Carrington Event - Declination GRW')
    for ax_i in ax:
        grid_plot(ax_i)
    return fig, ax


def load_table_data(filepath):
    GRW_D_df = pd.read_csv(filepath,
                           header=0)

    # dtype={'Date': str, 'Hour': int, 'minute': int, 'dec_deg': 'int64', 'dec_min': 'float64'}, na_values=[''])

    GRW_D_df['Datetime'] = pd.to_datetime(GRW_D_df['Date'], format='%d-%m-%Y')+pd.to_timedelta(
        GRW_D_df['Hour'].astype(int), unit='hours')+pd.to_timedelta(GRW_D_df['minute'].astype(int), unit='minutes')+timedelta(hours=36)
    GRW_D_df['datetime_shuffle'] = pd.to_datetime(GRW_D_df['Date'], format='%d-%m-%Y')+pd.to_timedelta(
        GRW_D_df['Hour'].astype(int), unit='hours')+pd.to_timedelta(GRW_D_df['minute'].astype(int), unit='minutes')+timedelta(hours=36)

    GRW_D_df['Dec'] = -1*(GRW_D_df['dec_deg'].to_numpy()+(1/60) *
                          GRW_D_df['dec_min'].to_numpy())

    GRW_D_df = GRW_D_df.set_index('Datetime', append=False)
    
    return GRW_D_df

    
def load_key_bartels(path_data = r'.\bartels'):
    dateparse = lambda x: datetime.strptime(x, '%Y-%m-%d %H:%M:%S')


    KEWH = pd.read_csv(os.path.join(path_data,
                           'Kew_H_digitization_from_Bartels_1937/Kew_H_0901_back_H.txt'),
                           sep='\t', parse_dates={'datetime': ['YYYY-MM-DD', 'hh:mm:ss']}, date_parser=dateparse)
    KEWD = pd.read_csv(os.path.join(path_data,
                           'Kew_D_digitization_from_Bartels_1937/Kew_D_0901_back_D.txt'),
                           sep='\t', parse_dates={'datetime': ['YYYY-MM-DD', 'hh:mm:ss']}, date_parser=dateparse)
    KEWZ = pd.read_csv(os.path.join(path_data,
                           'Kew_Z_digitization_from_Bartels_1937/Kew_Z_0901_back_Z.txt'),
                           sep='\t', parse_dates={'datetime': ['YYYY-MM-DD', 'hh:mm:ss']}, date_parser=dateparse)
    return KEWH,KEWD,KEWZ


def using_hist2d(ax, x, y, bins=(50, 50)):
    # https://stackoverflow.com/a/20105673/3015186
    # Answer by askewchan
    cmap1 = plt.cm.jet

    cmap1.set_under(color='white')
    bad_indices = np.isnan(x) | np.isnan(y)
    good_indices = ~bad_indices

    h = ax.hist2d(x[good_indices], y[good_indices], bins, cmap=cmap1, vmin=1,
                  norm=plt.colors.LogNorm(vmin=1, vmax=1000), cmin=1, cmax=1000)
    ax.set_aspect('equal', adjustable='box')
    ax.grid(zorder=0)
    ax.grid(b=True, which='major', c='k', ls='-', alpha=0.3, zorder=100)
    ax.minorticks_on()
    ax.grid(b=True, which='minor', c='k', ls='-', alpha=0.1)
    ax.axis('square')
    return h


#%% Plotting code starts here - set your own paths as required
# define paths
path_saveplot = './plots/'
path_data = './data/final/'

# read complete GRW dataset and add datetime
GRW = pd.read_csv(path_data + 'GRW_1859.hdz', sep='\t')
time_GRW = pd.to_datetime(pd.date_range(start='1859-08-25 00:00', end='1859-09-04 23:59', freq='1min'))
GRW_df = pd.DataFrame({'time':time_GRW, 'H':GRW['H'],
                       'D':GRW['D'],
                       'Z':GRW['Z']})

# read complete KEW dataset, add datetime 
KEW = pd.read_csv(path_data + 'KEW_1859.hdz', sep='\t')
time_KEW = pd.to_datetime(pd.date_range(start='1859-08-25 00:00', end='1859-09-05 23:59', freq='1min'))
KEW_df = pd.DataFrame({'time':time_KEW, 'H':KEW['H'], 
                       'D':KEW['D'],
                       'Z':KEW['Z']})
                       
# calculate rate of change dH/dt [nt/min] and reduce the time series by 1 minute to account for the np.diff
time_GRW_dH = pd.to_datetime(pd.date_range(start='1859-08-25 00:00', end='1859-09-04 23:58', freq='1min'))
time_KEW_dH = pd.to_datetime(pd.date_range(start='1859-08-25 00:00', end='1859-09-05 23:58', freq='1min'))

GRW_dH = pd.DataFrame({'time':time_GRW_dH, 'dH':np.diff(GRW_df['H'])})
KEW_dH = pd.DataFrame({'time':time_KEW_dH, 'dH':np.diff(KEW_df['H'])})

# calculate rate of change dD/dt [deg/min]
time_GRW_dD = pd.to_datetime(pd.date_range(start='1859-08-25 00:00', end='1859-09-04 23:58', freq='1min'))
time_KEW_dD = pd.to_datetime(pd.date_range(start='1859-08-25 00:00', end='1859-09-05 23:58', freq='1min'))

GRW_dD = pd.DataFrame({'time':time_GRW_dD, 'dD':np.diff(GRW_df['D'])})
KEW_dD = pd.DataFrame({'time':time_KEW_dD, 'dD':np.diff(KEW_df['D'])})


#%% plot Declination and Horizontal (GRW and KEW separate plot)
fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(20,15))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")

ax1.plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2) 
ax1_1 = ax1.twinx()
ax1.set_ylabel('GRW Declination [deg]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1_1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_ticklabels([])
ax1.grid(which='both')

ax2.plot(KEW_df['time'], KEW_df['D'], c='darkorange', linewidth=2)
ax2_2 = ax2.twinx()
ax2.set_ylabel('KEW Declination [deg]', fontsize=20, fontweight="bold")
ax2.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='major')
ax2.tick_params(axis='x',labelsize=15,which='minor')
ax2.tick_params(axis='y',labelsize=18)
ax2_2.tick_params(axis='y',labelsize=18)
ax2.grid(which='both')
   
fig.tight_layout()  
plt.savefig(path_saveplot + 'Carrington_D.png') 


fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(20,15))
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
ax1.plot(GRW_df['time'], GRW_df['H'], c='dodgerblue', linewidth=2)
ax1_1 = ax1.twinx()
ax1.set_ylabel('GRW Horizontal [nT]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1_1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_ticklabels([])
ax1.grid(which='both')

ax2.plot(KEW_df['time'], KEW_df['H'], c='darkorange', linewidth=2)   
ax2_2 = ax2.twinx()
ax2.set_ylabel('KEW Horizontal [nT]', fontsize=20, fontweight="bold")
ax2.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='major')
ax2.tick_params(axis='x',labelsize=15,which='minor')
ax2.tick_params(axis='y',labelsize=18)
ax2_2.tick_params(axis='y',labelsize=18)
ax2.grid(which='both')
    
fig.tight_layout() 
plt.savefig(path_saveplot + 'Carrington_H.png') 

# Plot Declination and Horizontal (GRW and KEW separate plot)
fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(20,15))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
ax1.plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2)
ax1.set_ylabel('Declination GRW [deg]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_ticklabels([])
ax1.grid(which='both')
    
ax2.plot(KEW_df['time'], KEW_df['D'], c='darkorange', linewidth=2)
ax2.set_ylabel('Declination KEW [deg]', fontsize=20, fontweight="bold")
ax2.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='both')
ax2.tick_params(axis='y',labelsize=18)
ax2.grid(which='both')
    
fig.tight_layout()  

fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(20,15))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
ax1.plot(GRW_df['time'], GRW_df['H'], c='dodgerblue', linewidth=2,)
ax1.set_ylabel('Horizontal GRW [nT]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_ticklabels([])
ax1.grid(which='both')
      
ax2.plot(KEW_df['time'], KEW_df['H'], c='darkorange', linewidth=2)
ax2.set_ylabel('Horizontal KEW [nT]', fontsize=20, fontweight="bold")
ax2.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='both')
ax2.tick_params(axis='y',labelsize=18)
ax2.grid(which='both')
    
fig.tight_layout()

# plot Declination and Horizontal (GRW and KEW same plot)
fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(20,15))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
grwD, = ax1.plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2, label="Greenwich")
kewD, = ax1.plot(KEW_df['time'], KEW_df['D'], c='darkorange', linewidth=2, label="Kew")
ax1.set_ylabel('Declination [deg]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_major_locator(mdates.HourLocator(interval=18))
ax1.xaxis.set_ticklabels([])
ax1.legend(handles=[grwD, kewD], prop={'size':18}, loc="upper left")
ax1.grid(which='both')
    
grwH, = ax2.plot(GRW_df['time'], GRW_df['H'], c='dodgerblue', linewidth=2, label="Greenwich")
kewH, = ax2.plot(KEW_df['time'], KEW_df['H'], c='darkorange', linewidth=2, label="Kew")
ax2.set_ylabel('Horizontal [nT]', fontsize=20, fontweight="bold")
ax2.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='both')
ax2.tick_params(axis='y',labelsize=18)
ax2.legend(handles=[grwH, kewH], prop={'size':18}, loc="upper left")
ax2.grid(which='both')
    
fig.tight_layout()   
plt.savefig(path_saveplot + 'Carrington_D_sameplot.png') 


# plot dH/dt (GRW and KEW separate plot)
fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(20,15))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
ax1.plot(GRW_dH['time'], GRW_dH['dH'], c='dodgerblue', linewidth=2,)
ax1.set_ylabel('dH/dt GRW [nT/min]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_ticklabels([])
ax1.grid(which='both')
      
ax2.plot(KEW_dH['time'], KEW_dH['dH'], c='darkorange', linewidth=2)
ax2.set_ylabel('dH/dt KEW [nT/min]', fontsize=20, fontweight="bold")
ax2.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='both')
ax2.tick_params(axis='y',labelsize=18)
ax2.grid(which='both')
    
fig.tight_layout()   

# plot dH/dt (GRW and KEW same plot)
fig, (ax1) = plt.subplots(1, sharex=True, figsize=(20,10))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
ax1.plot(GRW_dH['time'], GRW_dH['dH'], c='dodgerblue', linewidth=2, label="Greenwich")
ax1.plot(KEW_dH['time'], KEW_dH['dH'], c='darkorange', linewidth=2, label="Kew")
ax1.set_ylabel('dH/dt [nT/min]', fontsize=20, fontweight="bold")
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax1.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax1.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax1.tick_params(axis='x',labelsize=18,which='both')
ax1.tick_params(axis='y',labelsize=18)
ax1.legend(["Greenwich","Kew"], prop={'size':18}, loc="upper left")
ax1.grid(which='both')
    
fig.tight_layout()   
plt.savefig(path_saveplot + 'Carrington_dHdt_sameplot.png') 


#%%  scatter plot of GRW vs KEW
# Find the commonly occuring times in both dataframes
ind = KEW_df.time.isin(GRW_df.time) & GRW_df.time.isin(KEW_df.time)

fig, (ax1,ax2)  = plt.subplots(2, sharex=False, figsize=(10,18))
ax1.scatter(GRW_df[ind]['D'],KEW_df[ind]['D'], color='grey')
ax1.set_title('Scatter plot of Declination angle', fontsize=20, fontweight="bold")
ax1.set_ylabel('KEW variation [deg]', fontsize=16, fontweight="bold")
ax1.set_xlabel('GRW variation [deg]', fontsize=16, fontweight="bold")

ax2.scatter(GRW_df[ind]['H'],KEW_df[ind]['H'], color='grey')
ax2.set_title('Scatter plot of Horizontal strength', fontsize=20, fontweight="bold")
ax2.set_ylabel('KEW variation [nT]', fontsize=16, fontweight="bold")
ax2.set_xlabel('GRW variation [nT]', fontsize=16, fontweight="bold")
plt.savefig(path_saveplot + 'Carrington_scatter_plots.png') 


#%% Compute and plot correlation between the observatory components
import scipy.stats
# H stats
gv = np.array(GRW_df[ind]['H'])
kv =  np.array(KEW_df[ind]['H'])
# Clean out the NaNs
gvnn = gv[~np.isnan(gv) & ~np.isnan(kv)]
kvnn = kv[~np.isnan(gv) & ~np.isnan(kv)]
result = scipy.stats.linregress(gvnn,kvnn)
print('H correlation between GRW and KEW traces')
print(result)

# D stats
gv = np.array(GRW_df[ind]['D'])
kv =  np.array(KEW_df[ind]['D'])
# Clean out the NaNs
gvnn = gv[~np.isnan(gv) & ~np.isnan(kv)]
kvnn = kv[~np.isnan(gv) & ~np.isnan(kv)]
result = scipy.stats.linregress(gvnn,kvnn)
print('Dec correlation between GRW and KEW traces')
print(result)

#%% Add in the Bartels and plot all three curves plus spot values

# Spot values
table_filepath = r"..\data\spot_values\Benchmark_GRW_D.csv"
GRW_D_df = load_table_data(table_filepath)
#plot comparison between digitized and spot values for Declination
plot_D_comp(GRW_D_df, GRW_df)

#Load in spotvalues for H and Z
filepath = r"..\data\spot_values"
GRW_H_sv_df = pd.read_csv(os.path.join(filepath,'GRW_spotvalues_H.dat'),parse_dates= {"datetime" : ["year","month","day",'hh','mm']},header=0,sep='\t')
GRW_Z_sv_df = pd.read_csv(os.path.join(filepath,'GRW_spotvalues_Z.dat'),parse_dates= {"datetime" : ["year","month","day",'hh','mm']},header=0,sep='\t')

GRW_Z_sv_df['datetime']=pd.to_datetime(GRW_Z_sv_df['datetime'], format='%Y %m %d %H %M')+timedelta(hours=0)

GRW_H_sv_df['datetime']=pd.to_datetime(GRW_H_sv_df['datetime'], format='%Y %m %d %H %M')+timedelta(hours=0)

GRW_Z_sv_df=GRW_Z_sv_df.set_index('datetime', append=False)
GRW_H_sv_df=GRW_H_sv_df.set_index('datetime', append=False)

colours = ['lawngreen','hotpink','red']

fig, ax = plt.subplots(nrows=3, ncols=1, sharey=False,
                       sharex=True, figsize=(15, 5))
ax[0].plot(GRW_H_sv_df['Hfullfield'], 'mx', linewidth=2, label='GRW_H')
ax[1].plot(GRW_df['time'], GRW_df['H'], c=colours[0], linewidth=2)
ax[2].plot(GRW_df['time'], GRW_df['H'], c=colours[0], linewidth=2)
ax[2].plot(GRW_H_sv_df['Hfullfield'], 'mx', linewidth=2, label='GRW_H')

ax[0].set_title('Carrington Event - H GRW')
for ax_i in ax:
    grid_plot(ax_i)
    
    
fig, ax = plt.subplots(nrows=3, ncols=1, sharey=False,
                       sharex=True, figsize=(15, 5))
ax[0].plot(GRW_Z_sv_df['Zfullfield'], 'mx', linewidth=2, label='GRW_Z')
ax[1].plot(GRW_df['time'], GRW_df['Z'], c=colours[0], linewidth=2)
ax[2].plot(GRW_df['time'], GRW_df['Z'], c=colours[0], linewidth=2)
ax[2].plot(GRW_Z_sv_df['Zfullfield'], 'mx', linewidth=2, label='GRW_Z')

ax[0].set_title('Carrington Event - Z GRW')
for ax_i in ax:
    grid_plot(ax_i)
    
#%% All three types of data together
KEWH,KEWD,KEWZ = load_key_bartels()
KEW_D0 = -(20+(55/60))

H_B0 = 17470-800
Z_B0 = 44215-400

# Declination
fig, ax = plt.subplots(nrows=3, ncols=1, sharey=False,
                         sharex=True, figsize=(15, 5))
ax[0].plot(GRW_D_df['Dec'], 'mx', linewidth=2, label='GRW_D')
ax[1].plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2)
ax[2].plot(GRW_D_df['Dec'], 'mx', linewidth=2, label='GRW_D')
ax[2].plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2)
ax[0].set_title('Carrington Event - Declination GRW')
#ax_var_d= ax[2].twinx()
ax[2].plot(KEWD.datetime.values, KEW_D0+(-1*KEWD[["rawD('')"]].values/60))
ax[2].plot(KEW_df['time'], KEW_df['D'], c=colours[2], linewidth=2)
for ax_i in ax:
    grid_plot(ax_i)

# Horizontal 
fig, ax = plt.subplots(nrows=3, ncols=1, sharey=False,
                       sharex=True, figsize=(15, 15))
ax[0].plot(GRW_H_sv_df['Hfullfield'], 'mx', linewidth=2, label='GRW_H')
ax[1].plot(GRW_df['time'], GRW_df['H'], c=colours[0], linewidth=2)
ax[2].plot(GRW_df['time'], GRW_df['H'], c=colours[0], linewidth=2)
ax[2].plot(GRW_H_sv_df['Hfullfield'], 'mx', linewidth=2, label='GRW_H')
#ax_var_h=ax[2].twinx()
ax[2].plot(KEWH.datetime.values, H_B0+KEWH[["rawH(nT)"]].values)
ax[2].plot(KEW_df['time'], KEW_df['H'], c=colours[2], linewidth=2)
ax[0].set_title(f'Carrington Event - New baseline ({H_B0}nT), flip variations, H, GRW')
for ax_i in ax:
    grid_plot(ax_i)
    
#Vertical 
fig, ax = plt.subplots(nrows=3, ncols=1, sharey=False,
                       sharex=True, figsize=(15, 15))
ax[0].plot(GRW_Z_sv_df['Zfullfield'], 'mx', linewidth=2, label='GRW_Z')
ax[1].plot(GRW_df['time'], GRW_df['Z'], c=colours[0], linewidth=2)
ax[2].plot(GRW_df['time'], GRW_df['Z'], c=colours[0], linewidth=2)
ax[2].plot(GRW_Z_sv_df['Zfullfield'], 'mx', linewidth=2, label='GRW_Z')
ax[2].plot(KEWZ.datetime.values, Z_B0+KEWZ[["rawZ(nT)"]].values)
ax[2].plot(KEW_df['time'],KEW_df['Z'], c=colours[2], linewidth=2)
ax[0].set_title(f'Carrington Event - New baseline ({Z_B0}nT), flip variations, Z, GRW')
for ax_i in ax:
    grid_plot(ax_i)


#%% Plots for the paper
# ======================

# Plot Declination, Horizontal and Vertical (GRW and KEW same plot)
fig, (ax1, ax2, ax3) = plt.subplots(3, sharex=True, figsize=(18,22))
    
ax1.set_title('25th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
grwD, = ax1.plot(GRW_df['time'], GRW_df['D'], c='dodgerblue', linewidth=2, label="Greenwich")
kewD, = ax1.plot(KEW_df['time'], KEW_df['D'], c='darkorange', linewidth=2, label="Kew")
ax1.set_ylabel('Declination [deg]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_major_locator(mdates.HourLocator(interval=18))
ax1.xaxis.set_ticklabels([])
ax1.legend(handles=[grwD, kewD], prop={'size':18}, loc="upper left")
ax1.grid(which='both')
    
grwH, = ax2.plot(GRW_df['time'], GRW_df['H'], c='dodgerblue', linewidth=2, label="Greenwich")
kewH, = ax2.plot(KEW_df['time'], KEW_df['H'], c='darkorange', linewidth=2, label="Kew")
ax2.set_ylabel('Horizontal [nT]', fontsize=20, fontweight="bold")
ax2.tick_params(axis='y',labelsize=18)
ax2.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=18))
ax2.xaxis.set_ticklabels([])
ax2.legend(handles=[grwH, kewH], prop={'size':18}, loc="upper left")
ax2.grid(which='both')

grwZ, = ax3.plot(GRW_df['time'], GRW_df['Z'], c='dodgerblue', linewidth=2, label="Greenwich")
kewZ, = ax3.plot(KEW_df['time'], KEW_df['Z'], c='darkorange', linewidth=2, label="Kew")
ax3.set_ylabel('Vertical [nT]', fontsize=20, fontweight="bold")
ax3.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax3.set_xlim([dt.datetime(1859, 8, 25, 0), dt.datetime(1859, 9, 5, 12)])
ax3.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax3.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))

ax3.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax3.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax3.tick_params(axis='x',labelsize=14,which='both')
ax3.tick_params(axis='y',labelsize=14)
ax3.legend(handles=[grwH, kewH], prop={'size':18}, loc="upper left")
ax3.grid(which='both')
    
fig.tight_layout()   
plt.savefig(path_saveplot + 'Carrington_DHZ_GRW_KEW_sameplot.pdf') 

#%% H and D scatter plots

fig, (ax1,ax2)  = plt.subplots(2, sharex=False, figsize=(9,16))
ax1.grid(which='both')
ax1.scatter(GRW_df[ind]['D'],KEW_df[ind]['D'], color='olive')
ax1.set_title('Scatter plot of Declination angle', fontsize=20, fontweight="bold")
ax1.set_ylabel('KEW variation [deg]', fontsize=16, fontweight="bold")
ax1.set_xlabel('GRW variation [deg]', fontsize=16, fontweight="bold")

ax2.grid(which='both')
ax2.scatter(GRW_df[ind]['H'],KEW_df[ind]['H'], color='olive')
ax2.set_title('Scatter plot of Horizontal strength', fontsize=20, fontweight="bold")
ax2.set_ylabel('KEW variation [nT]', fontsize=16, fontweight="bold")
ax2.set_xlabel('GRW variation [nT]', fontsize=16, fontweight="bold")

plt.savefig(path_saveplot + 'Carrington_scatter_plots.pdf') 

#%% Rate of change plots dD and dH


# plot dH/dt (GRW and KEW same plot)
fig, (ax1, ax2) = plt.subplots(2, sharex=True, figsize=(18,15))

ax1.set_title('27th Aug 1859 - 5th Sep 1859', fontsize=25, fontweight="bold")
 
ax1.plot(GRW_dD['time'], GRW_dD['dD']*60, c='dodgerblue', linewidth=2, label="Greenwich")
ax1.plot(KEW_dD['time'], KEW_dD['dD']*60, c='darkorange', linewidth=2, label="Kew")
ax1.set_ylabel('dD/dt [arc-min/min]', fontsize=20, fontweight="bold")
ax1.set_xlim([dt.datetime(1859, 8, 27, 0), dt.datetime(1859, 9, 5, 12)])
ax1.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax1.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax1.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax1.tick_params(axis='x',labelsize=18,which='both')
ax1.tick_params(axis='y',labelsize=18)
ax1.legend(["Greenwich","Kew"], prop={'size':18}, loc="upper left")
ax1.grid(which='both')
     
ax2.plot(GRW_dH['time'], GRW_dH['dH'], c='dodgerblue', linewidth=2, label="Greenwich")
ax2.plot(KEW_dH['time'], KEW_dH['dH'], c='darkorange', linewidth=2, label="Kew")
ax2.set_ylabel('dH/dt [nT/min]', fontsize=20, fontweight="bold")
ax2.set_xlim([dt.datetime(1859, 8, 27, 0), dt.datetime(1859, 9, 5, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))
ax2.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax2.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax2.tick_params(axis='x',labelsize=18,which='both')
ax2.tick_params(axis='y',labelsize=18)
ax2.legend(["Greenwich","Kew"], prop={'size':18}, loc="upper left")
ax2.grid(which='both')
    
fig.tight_layout()   
plt.savefig(path_saveplot + 'Carrington_dBdt_GRW_KEW_sameplot.pdf') 

#%% DHZ with Bartels and 'spot' values plotted 

# Plot Declination, Horizontal and Vertical (GRW and KEW same plot)
fig, (ax1, ax2, ax3) = plt.subplots(3, sharex=True, figsize=(18,22))

KEW_D0 = -(20+(50/60))
H_B0 = 17400
Z_B0 = 44215-400

ax1.set_title('31st Aug 1859 - 4th Sep 1859', fontsize=25, fontweight="bold")
 
grwD, = ax1.plot(GRW_df['time'], GRW_df['D'], c='lightskyblue', linewidth=2, label="Greenwich")
kewD, = ax1.plot(KEW_df['time'], KEW_df['D'], c='bisque', linewidth=2, label="Kew")
grwSV, = ax1.plot(GRW_D_df['Dec'], 'mx', linewidth=2, label='GRW Spot')
bartD, = ax1.plot(KEWD.datetime.values, KEW_D0+(-1*KEWD[["rawD('')"]].values/60), c='red', label='KEW Bartels')

ax1.set_ylabel('Declination [deg]', fontsize=20, fontweight="bold")
ax1.tick_params(axis='y',labelsize=18)
ax1.set_xlim([dt.datetime(1859, 8, 31, 0), dt.datetime(1859, 9, 4, 12)])
ax1.xaxis.set_major_locator(mdates.HourLocator(interval=18))
ax1.xaxis.set_ticklabels([])
ax1.legend(handles=[grwD, kewD, grwSV, bartD], prop={'size':18}, loc="upper left")
ax1.grid(which='both')
    
grwH, = ax2.plot(GRW_df['time'], GRW_df['H'], c='lightskyblue', linewidth=2, label="Greenwich")
kewH, = ax2.plot(KEW_df['time'], KEW_df['H'], c='bisque', linewidth=2, label="Kew")
grwSV, ax2.plot(GRW_H_sv_df['Hfullfield'], 'mx', linewidth=2, label='GRW Spot')
bartH, = ax2.plot(KEWH.datetime.values, H_B0+KEWH[["subtractedH(nT)"]].values, c='red', label='KEW Bartels')

ax2.set_ylabel('Horizontal [nT]', fontsize=20, fontweight="bold")
ax2.tick_params(axis='y',labelsize=18)
ax2.set_xlim([dt.datetime(1859, 8, 31, 0), dt.datetime(1859, 9, 4, 12)])
ax2.xaxis.set_major_locator(mdates.HourLocator(interval=18))
ax2.xaxis.set_ticklabels([])
ax2.legend(handles=[grwH, kewH, grwSV, bartH], prop={'size':18}, loc="upper left")
ax2.grid(which='both')

grwZ, = ax3.plot(GRW_df['time'], GRW_df['Z'], c='lightskyblue', linewidth=2, label="Greenwich")
kewZ, = ax3.plot(KEW_df['time'], KEW_df['Z'], c='bisque', linewidth=2, label="Kew")
grwSV, = ax3.plot(GRW_Z_sv_df['Zfullfield'], 'mx', linewidth=2, label='GRW Spot')
bartZ, = ax3.plot(KEWZ.datetime.values, Z_B0+KEWZ[["rawZ(nT)"]].values, c='red', label='KEW Bartels')


ax3.set_ylabel('Vertical [nT]', fontsize=20, fontweight="bold")
ax3.set_xlabel('Date & Time [UT]', fontsize=20, fontweight="bold")
ax3.set_xlim([dt.datetime(1859, 8, 31, 0), dt.datetime(1859, 9, 4, 12)])
ax3.xaxis.set_major_locator(mdates.HourLocator(interval=24))
ax3.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%d-%b'))

ax3.xaxis.set_minor_locator(mdates.HourLocator(interval=12))
ax3.xaxis.set_minor_formatter(mdates.DateFormatter('%H:%M'))
ax3.tick_params(axis='x',labelsize=14,which='both')
ax3.tick_params(axis='y',labelsize=14)
ax3.legend(handles=[grwH, kewH, grwSV, bartZ], prop={'size':18}, loc="upper left")
ax3.grid(which='both')
    
fig.tight_layout()   
plt.savefig(path_saveplot + 'Carrington_DHZ_GRW_KEW_Spot_Bartels_sameplot.pdf') 
