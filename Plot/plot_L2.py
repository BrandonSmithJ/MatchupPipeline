#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#from pipeline.MDNs.MDN_MODIS_VIIRS_OLCI import image_estimates, get_tile_data, get_sensor_bands
from MDN import image_estimates, get_tile_data, get_sensor_bands
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

import numpy as np

from netCDF4 import Dataset
from pathlib import Path 

from MDN.parameters import get_args
from MDN.utils      import closest_wavelength
from MDN.plot_utils import add_identity, add_stats_box
from MDN.metrics    import mdsa,slope,sspb,r_squared
from MDN            import map_cube, overlay_rgb_mdnProducts, get_tile_geographic_info
from MDN            import display_sat_rgb, find_rgb_img

from pipeline.utils.product_name import product_name
from pipeline.utils.fix_projection import fix_projection
from pipeline.Plot.create_geotiff import create_geotiff
from pipeline.utils.identify_subsensor import identify_subsensor
import pandas as pd
import matplotlib.colors as colors
import matplotlib.pyplot as plt 

import numpy as np
import time 
import os
from PIL import Image

from celery.utils.log import get_task_logger
logger = get_task_logger('pipeline')

def save_nc(inp_file,out_path,products,slices,overwrite,wvls_dict,prefix='AQV',uncerts_lower=None,uncerts_upper=None,):
    ''' Saves products onto the L2 tile'''

    filename = inp_file
    new_fn   = out_path

    if not Path(new_fn).exists() or overwrite:
            os.system(f'cp {filename} {new_fn}')

    with Dataset(new_fn, 'a') as dst:
        if 'geophysical_data' in dst.groups.keys():
                dst = dst['geophysical_data']

        
        for product in  slices.keys():
                #if product in ['aph','ad','ag']:
                    #for i,spectral_i in product
                #else:
                if uncerts_lower is not None:
                    uncert_lower = uncerts_lower[:,:,slices[product]].astype(np.float32) 
                if uncerts_upper is not None:
                    uncert_upper = uncerts_upper[:,:,slices[product]].astype(np.float32)
                prod   = products[:,:,slices[product]].astype(np.float32)
                wavelengths = wvls_dict[product] if product in wvls_dict else []
                print(product,prod.shape[-1])
                for i in range(prod.shape[-1]):
                    
                    varname = f'{prefix}_{product}' if prod.shape[-1] < 2 else f'{prefix}_{product}_{wavelengths[i]}'
                    print(varname,np.shape(prod[:,:,i]))
                    if varname not in dst.variables.keys():
                        dims = dst[[k for k in dst.variables.keys() if 'Rrs' in k or 'Rw' in k][0]].get_dims()
                        dst.createVariable(varname, np.float32, [d.name for d in dims], fill_value=-999)
                    dst[varname][:] = np.squeeze(prod[:,:,i]) # if prod.shape[-1] == #np.squeeze(products[:,:,slices[product]].astype(np.float32))
                    if uncerts_lower is not None:
                        varname = f'{prefix}_{product}_uncert_lower' if prod.shape[-1] < 2 else f'{prefix}_{product}_{wavelengths[i]}_uncert_lower'
                        print(varname,np.shape(uncert_lower[:,:,i]))
                        if varname not in dst.variables.keys():
                            dims = dst[[k for k in dst.variables.keys() if 'Rrs' in k or 'Rw' in k][0]].get_dims()
                            dst.createVariable(varname, np.float32, [d.name for d in dims], fill_value=-999)
                        dst[varname][:] = np.squeeze(uncert_lower[:,:,i]) # if prod.shape[-1] == #np.squeeze(products[:,:,slices[product]].astype(np.float32))
                    if uncerts_upper is not None:
                        varname = f'{prefix}_{product}_uncert_upper' if prod.shape[-1] < 2 else f'{prefix}_{product}_{wavelengths[i]}_uncert_upper'
                        print(varname,np.shape(uncert_upper[:,:,i]))
                        if varname not in dst.variables.keys():
                            dims = dst[[k for k in dst.variables.keys() if 'Rrs' in k or 'Rw' in k][0]].get_dims()
                            dst.createVariable(varname, np.float32, [d.name for d in dims], fill_value=-999)
                        dst[varname][:] = np.squeeze(uncert_upper[:,:,i]) # if prod.shape[-1] == #np.squeeze(products[:,:,slices[product]].astype(np.float32))

    message = f"In save_nc: Copying {new_fn} to: {filename}"
    logger.warn(message)
    print(message) 
    copy_status = os.system(f'cp {new_fn} {filename}')
    logger.warn(f"Copy returned: {copy_status}")


def convert_png_to_jpg(inp_file,output_file):
    png = Image.open(inp_file)
    png = png.convert('RGB')
    png.save(output_file)


def gamma_stretch(data, gamma=2): 
    ''' Apply gamma stretching to brighten imagery '''
    return (255. * data ** 0.5).astype(np.uint8) 

def rgb_enhance(rgb:'np.ndarray') -> 'np.ndaray':
    """ Rescale a rgb image to enhance the visual quality, adapted from:
    https://gis.stackexchange.com/questions/350663/automated-image-enhancement-in-python
    
    Parameters:
    rgb : numpy.ndarray of type float - size row*col*3
    
    Returns:
    rgb_enhanced: numpy.ndarray of type float - size row*col*3
    
    """
    
    import skimage.exposure as exposure
    import numpy as np
    
    rgb_vector = rgb.reshape([rgb.shape[0] * rgb.shape[1], rgb.shape[2]])
    rgb_vector = rgb_vector[~np.isnan(rgb_vector).any(axis=1)]
    
    # Get cutoff values based on standard deviations. Ideally these would be 
    # on either side of each histogram peak and cutoff the tail. 
    lims = []
    for i in range(3):
        x = np.mean(rgb_vector[:, i])
        sd = np.std(rgb_vector[:, i])
        low = x-(1.75*sd)  # Adjust the coefficient here if the image doesn't look right
        high = x + (1.75 * sd)  # Adjust the coefficient here if the image doesn't look right
        if low < 0:
            low = 0
        if high > 1:
            high = 1
        lims.append((low, high))
    
    r = exposure.rescale_intensity(rgb[:, :, 0], in_range=lims[0])
    g = exposure.rescale_intensity(rgb[:, :, 1], in_range=lims[1])
    b = exposure.rescale_intensity(rgb[:, :, 2], in_range=lims[2])
    rgb_enhanced = np.dstack((r, g, b))
    
    return rgb_enhanced

def rgb_enhance_2(rgb,gamma=1,low_percent=5,high_percent=98):
    rgb_gamma     = rgb**gamma
    bsc           = np.nanpercentile(rgb_gamma, (low_percent,high_percent))
    rgb_gamma_bsc = np.interp(rgb_gamma, bsc, [0, 1])
    return rgb_gamma_bsc

def extract_lat_lon(image):
    if 'lon' in image.variables.keys() and 'lat' in image.variables.keys():
        return image['lat'][:], image['lon'][:] 

    if 'longitude' in image.variables.keys() and 'latitude' in image.variables.keys():
        return image['latitude'][:], image['longitude'][:]

    if 'Longitude' in image.variables.keys() and 'Latitude' in image.variables.keys():
        return image['Latitude'][:], image['Longitude'][:]

    return image['navigation_data']['latitude'][:], image['navigation_data']['longitude'][:]

def extract_data(image, avail_bands, req_bands, allow_neg=False, key='Rrs',apply_min_threshold = False,cholesky_min_val=1e-7):
    ''' Extract the requested bands from a given NetCDF object '''

    if key == 'rhos':
        key = 'rhos' if any('rhos' in word for  word in image.variables.keys()) else 'Rrs' 
        key = 'rayleigh_corrected' if  any('rayleigh_corrected' in word for  word in image.variables.keys()) else key
        key = 'Rw' if  any('Rw' in word for  word in image.variables.keys()) else key
    def extract(requested):
        bands = [closest_wavelength(band, avail_bands,tol=50 if key == ['rhos','rayleigh_corrected'] else 50) for band in requested]
        # avail_bands = list(image['sensor_band_parameters'].variables['wavelength'][:])
        # bands = [closest_wavelength(band, avail_bands) for band in requested]
        div   = np.pi if key == 'Rw' else 1
        if key == 'Rw': return np.ma.stack([image[f'{key}{band}'][:]/ div  for band in bands], axis=-1)
        return np.ma.stack([image[f'{key}_{band}'][:]/ div  for band in bands], axis=-1) if 'Rrs' not in image.variables.keys() else np.ma.stack([image[key][:,:,avail_bands.index(b) ] / div for b in bands], axis=-1)
    
    # Extract the requested bands from the image object     
    extracted = extract(req_bands)

    # Set any values <= 0 to nan if we disallow negatives
    if not allow_neg: 
        extracted[extracted <= 0] = np.nan
    if apply_min_threshold:
        extracted[extracted<cholesky_min_val] = np.nan

    # Return the data, filling any masked values with nan
    return extracted.filled(fill_value=np.nan)

def fix_rgb_errors(rgb,nan_val=250):
    min_val = .1
    max_val = 10
    bool_01 = np.logical_or((rgb[:,:,0]/rgb[:,:,1] > max_val), (rgb[:,:,0]/rgb[:,:,1] < min_val))
    bool_02 = np.logical_or((rgb[:,:,0]/rgb[:,:,2] > max_val), (rgb[:,:,0]/rgb[:,:,2] < min_val))
    bool_21 = np.logical_or((rgb[:,:,2]/rgb[:,:,1] > max_val), (rgb[:,:,2]/rgb[:,:,1] < min_val))
    final_bool = np.logical_or(np.logical_or(bool_01,bool_02),bool_21)
    rgb[final_bool,:] = nan_val#.astype(np.uint8) 
    rgb[np.any(rgb<=1,axis=2),:] = nan_val#.astype(np.uint8) 
    rgb[np.any(rgb>=250,axis=2),:] = nan_val#.astype(np.uint8) 
    return rgb

def plot_product(ax, title, product, rgb, vmin, vmax):
    ''' Plot a given product on the axis using vmin/vmax as the 
        colorbar min/max, and rgb as the visible background '''
    # ax.imshow( fix_rgb_errors(gamma_stretch(rgb) ))
    ax.imshow( rgb_enhance(rgb) )
    ax.axis('off')
    ax.set_title(title.upper())

    norm = colors.LogNorm(vmin=vmin, vmax=vmax)
    img  = ax.imshow(np.squeeze(product), norm=norm, cmap='turbo',interpolation='nearest')
    plt.colorbar(img, ax=ax,fraction=0.046, pad=0.04)

def plot_products(sensor, inp_file, out_path, date, dataset, ac_method, product = 'chl,tss,cdom',overwrite=True, fix_projection_Rrs = False,save_nc_bool=False,save_tif_bool=False):
    sat_suffix=''
    uncerts_lower = None
    uncerts_upper = None
    if sensor == 'OCI': sensor='PACE'
    if sensor in ['S2A','S2B']:
        sensor = 'MSI'
        product = 'chl,tss,cdom'
    if sensor in ['OLCI','S3A','S3B']: 
        sat_suffix= '-sat'
        product   = 'chl,tss,cdom,pc'
    if sensor in ['PACE']: 
        product  = 'aph,chl,tss,pc,ad,ag,cdom'
    if sensor in ['VI','MOD','MERIS']:
        product = 'Chl,TSS,aCDOM443,aCDOM555,aNAP443,aNAP555,aph443,aph488,aph555,aph667'

    wvls_dict = {'aph': get_sensor_bands('PACE-aph'),
                 'ag':  get_sensor_bands('PACE-adag'),
                 'ad':  get_sensor_bands('PACE-adag'),}
        #PACE_aph_wvls  = get_sensor_bands('PACE-aph')
        #PACE_adag_wvls = get_sensor_bands('PACE-adag')
    
    #Identifies the subsensor from input path
    if sensor not in ['MSI','MOD']:
        sensor = identify_subsensor(inp_file,sensor)
    kwargs = {
        'sensor'        : sensor,
        'product'       : product,
        'sat_bands'     : True,
        'benchmark'     : False,
    }

    req_bands = get_sensor_bands(sensor, get_args(**kwargs))
    rgb_bands = [640, 550, 440]

    location = Path(inp_file)
    loc = str(location).split('/')[-2] 
    Aqua_or_Terra  = str(location).split('/')[-4][0] 
    
    out_path = Path(out_path).joinpath('Imagery')
    out_path.mkdir(exist_ok=True, parents=True)
    png_filename = product_name(inp_file=inp_file,out_path=out_path,date=date,dataset=dataset,sensor=sensor,ac_method=ac_method,product=product,extension='.png',prefix='AQV')
    jpg_filename = product_name(inp_file=inp_file,out_path=out_path,date=date,dataset=dataset,sensor=sensor,ac_method=ac_method,product=product,extension='.jpg',prefix='AQV')

    geotiff_filename = product_name(inp_file=inp_file,out_path=out_path,date=date,dataset=dataset,sensor=sensor,ac_method=ac_method,product=product,extension='.tif',prefix='AQV')
    nc_filename_pardees = product_name(inp_file=inp_file,out_path=out_path,date=date,dataset=dataset,sensor=sensor,ac_method=ac_method,product=product,extension='.nc',prefix='AQV')
    nc_filename      = inp_file.parent.joinpath(Path(nc_filename_pardees).name)

    if os.path.exists(png_filename) and not overwrite:
        print(png_filename,f'exists, moving to next location')
        return nc_filename if os.path.exists(nc_filename) else False
    time_start = time.time()

    # Load data, using rhos as the visible background
    
    if sensor in ['OCI','PACE'] and ac_method in ['acolite']:
        
        with Dataset(location,'r+') as image:
            unused_wavelengths = ['Rrs_blue_601', 'Rrs_blue_603', 'Rrs_blue_606']
            original_keys = list(image.variables.keys())
            for acolite_key in original_keys:
                if acolite_key in unused_wavelengths:
                    if  acolite_key.replace('rhos_','RHOS_').replace('rhot_','RHOT_').replace('Rrs_','RRS_') not in image.variables.keys():
                        print("Renaming",acolite_key,acolite_key.replace('rhos_','RHOS_').replace('rhot_','RHOT_').replace('Rrs_','RRS_'))
                        image.renameVariable(acolite_key, acolite_key.replace('rhos_','RHOS_').replace('rhot_','RHOT_').replace('Rrs_','RRS_'))
                else:
                    if acolite_key.replace('red_','').replace('blue_','').replace('SWIR_','') not in image.variables.keys():
                        print("Renaming",acolite_key, acolite_key.replace('red_','').replace('blue_','').replace('SWIR_',''))
                        image.renameVariable(acolite_key, acolite_key.replace('red_','').replace('blue_','').replace('SWIR_',''))

    image = Dataset(location, 'a' if sensor in ['VI'] and 'acolite' in str(location) else 'r')
    
    if sensor in ['VI'] and 'acolite' in str(location):
        wavelength_rename_dict = {k: k.split('_')[0] + '_' +  k.split('_')[-1] for k in image.variables.keys() if ('Rrs_' in k or 'Rw' in k or 'rhos' in k) and 'unc' not in k}
        for key, val in wavelength_rename_dict.items():
            if 'I0' not in key and '_M' in key:
                if 'Rrs_557' == val: val = 'Rrs_556'
                if 'rhos_557' == val: val = 'rhos_556'
                print('Rewriting ',key,' to ',val)
                image.renameVariable(key,val)
        image.close()
        image = Dataset(location, 'r')

    im_lat, im_lon = extract_lat_lon(image)
    image = image['geophysical_data'] if ac_method == 'l2gen' else image if ac_method == 'acolite' else image
    if sensor in ['VI'] and 'acolite' in str(location): 
        bands = sorted([int(k.split('_')[-1]) for k in image.variables.keys() if ('Rrs_' in k or 'Rw' in k) and 'unc' not in k])
    else:
        bands = sorted([int(k.replace('Rrs_', '').replace('Rw', '').replace('red_', '').replace('blue_', '').replace('SWIR_', '').replace('nm', '')) for k in image.variables.keys() if ('Rrs_' in k or 'Rw' in k) and 'unc' not in k]) #sorted([int(k.replace('Rrs_', '').replace('Rw', '')) for k in image.variables.keys() if ('Rrs_' in k or 'Rw' in k) and 'unc' not in k])

    if not bands:
        bands = list(image['sensor_band_parameters'].variables['wavelength'][:])
    #bands = list(image['sensor_band_parameters'].variables['wavelength'][:]) if not bands else bands
    if 'aquaverse' not in str(inp_file):
        
        bands, Rrs =  get_tile_data(location, sensor+sat_suffix,allow_neg=False,flipud=False)
        lon, lat, extent = get_tile_geographic_info(location)

        #Rrs   = extract_data(image, bands, req_bands,allow_neg=False,apply_min_threshold = True)
    #if sensor in ['PACE']: Rrs = Rrs[::-1, :, :]
    #Flips only products #if sensor in ['VI'] or (Aqua_or_Terra =='A' and 'MOD' in sensor): Rrs = Rrs[::-1, ::-1, :] 

    #rgb   = extract_data(image, bands, rgb_bands,key='rhos')
    rgb   = display_sat_rgb(location, sensor, figsize=(14,7), title=f"{sensor} image of {location} on {date}", ipython_mode=True, flipud=False, auto_determine_L1B=False)
    
    #plot rgb with lat_lon overlay
    from pipeline.Plot.plot_RGB_site import overlay_sites
    from pipeline.utils.add_scale    import add_scale
    if True:
        #from acolite.acolite.shared.rgb_stretch import rgb_stretch
        rgb_plot   = rgb_enhance_2(extract_data(image, bands, rgb_bands,key='rhos'))
        site_name = str(inp_file.parent.stem).split('_')[-1]#[:-2]
        rgb_png   = '/'.join(png_filename.split('/')[:-1]) + '/' + '_'.join(png_filename.split('/')[-1].split('_')[1:-3]) + '_rgb.png'
        rgb_plot, extent_plot, (im_lat_plot, im_lon_plot)  = fix_projection(rgb_plot,im_lon,im_lat,reproject=False,nearestNeighborInterp=False, sparse_resample=True)
        
        overlay_sites(im_lat_plot,im_lon_plot,rgb_plot,extent_plot,site_name=site_name,sites_filename=rgb_png)
        
        #overlay_sites(im_lat_plot,im_lon_plot,rgb_stretch(rgb_plot),extent_plot,site_name=site_name,sites_filename=rgb_png)


    #if sensor in ['PACE']: rgb = rgb[::-1, :, :] 
    #Flips only products #if sensor in ['VI'] or (Aqua_or_Terra =='A' and 'MOD' in sensor): rgb = rgb[::-1, ::-1, :]
    if 'aquaverse' not in str(inp_file):
        products = np.full((np.shape(Rrs)[0],np.shape(Rrs)[1],3), -999)
        slices   = {'chl':0,'tss':1,'cdom':2}
    if fix_projection_Rrs:
        try:
            #products, slices = image_estimates(Rrs, **kwargs)
            products, uncerts_lower, uncerts_upper, slices = map_cube(np.asarray(Rrs), bands, sensor, product, flg_uncert=True, scaler_mode="invert",uncert_mode="bound")
            #products, uncerts, slices = map_cube(np.asarray(Rrs), bands, sensor, product, flg_uncert=True, scaler_mode="invert")
 #map_cube(np.asarray(Rrs), bands, sensor, product)

        except:
            print('----------------------------------')
            print('Failed to produce products for ', png_filename)
            print('----------------------------------')
            return nc_filename if os.path.exists(nc_filename) else False
    
        rgb, extent, (_, _)  = fix_projection(rgb,im_lon,im_lat,reproject=False,nearestNeighborInterp=False, sparse_resample=True)

        Rrs, extent, (im_lon, im_lat)  = fix_projection(Rrs,im_lon,im_lat,reproject=False,nearestNeighborInterp=False, sparse_resample=True)        

    try:
        if 'aquaverse' in str(inp_file):
            import netCDF4
            nc     = netCDF4.Dataset(inp_file)
            zsd    = nc['Zsd'][:][...,np.newaxis]
            tss    = nc['TSS'][:][...,np.newaxis]
            chl    = nc['Chla'][:][...,np.newaxis]
            slices = {'zsd' : slice(0,1),'tss':slice(1,2),'chl':slice(2,3)}
            products = np.concatenate((zsd,tss,chl),axis=2)
        else:
            products, uncerts_lower, uncerts_upper, slices = map_cube(np.asarray(Rrs), bands, sensor, product, flg_uncert=True, scaler_mode="invert",uncert_mode="bound")
            #products, uncerts, slices = map_cube(np.asarray(Rrs), bands, sensor, product, flg_uncert=True, scaler_mode="invert")

            #products, slices = map_cube(np.asarray(Rrs), bands, sensor, product)
            #products, slices = image_estimates(Rrs, **kwargs)

    except:
        print('----------------------------------')
        print('Failed to produce products for ', png_filename)
        print('----------------------------------')
        if not fix_projection_Rrs:
            save_nc(inp_file,nc_filename,products,slices,overwrite,wvls_dict,uncerts_lower = uncerts_lower ,uncerts_upper = uncerts_upper)
            if save_nc_bool and overwrite: os.system(f'cp {nc_filename} {nc_filename_pardees}') #save_nc(inp_file,nc_filename,products,uncerts,slices,overwrite,wvls_dict)
        return nc_filename if os.path.exists(nc_filename) else False

    # Create plot for each product, bounding the colorbar per product
    f, axes = plt.subplots(1, len(slices), figsize=(4*len(slices), 8))
    bounds  = {
        'chl' : (1,  100),
        'tss' : (1,  100),
        'pc'  : (0.1,  100),
        'cdom': (0.1, 3),
        'zsd' : (0.1,  10),
    }
    for i, (key, idx) in enumerate(slices.items()):
        if key not in ['zsd','chl','tss','cdom','pc']: continue
        plot_product(np.atleast_1d(axes)[i], key, products[..., idx], rgb, *bounds[key])


    f.suptitle(f'{loc} {location.stem} {date} {sensor}')
    f.subplots_adjust(top=0.88)
    plt.tight_layout()

    plt.savefig(png_filename)
    convert_png_to_jpg(png_filename,jpg_filename)
    print(f'Generated',png_filename,geotiff_filename,jpg_filename,'in {time.time()-time_start:.1f} seconds')
    print(np.shape(products),len(products))
    plot_individual_products_bool = True 
    if plot_individual_products_bool and ac_method not in ['aquaverse']:
        for i, (key, idx) in enumerate(slices.items()):
            if key  in ['chl','tss','cdom','pc']: #continue
                str1 = f"MDN {key} predictions"
                figu = overlay_rgb_mdnProducts(rgb, products[:,:, idx], extent, img_uncert_lower= uncerts_lower[:,:, idx],img_uncert_upper= uncerts_upper[:,:, idx],product_name=str1, pred_ticks= [-2, -1, 0, 1, 2], pred_uncert_ticks = [-2, -1, 0, 1, 2], figsize=(16, 7))
                png_filename = product_name(inp_file=inp_file,out_path=out_path,date=date,dataset=dataset,sensor=sensor,ac_method=ac_method,product=key,extension='.png',prefix='AQV')
                plt.savefig(png_filename)
            elif ac_method not in ['aquaverse']:
                if sensor in ['PACE']:
                    if key == 'aph':       
                        key_bands = get_sensor_bands(f'{sensor}-aph')
                        plotting_bands = [6,16,28,42,51]
                        pred_ticks = [-2,-1,0,1]

                    if key in ['ad','ag']: 
                        key_bands = get_sensor_bands(f'{sensor}-adag')
                        plotting_bands = [1,3,6]
                        pred_ticks = [-2,-1,0,1]
                
                    for plotting_band in plotting_bands:
                        current_wavelength = key_bands[plotting_band]
                        str1 = f"MDN {key}({current_wavelength}) predictions"
                        figu = overlay_rgb_mdnProducts(rgb, products[:,:, idx][:,:,plotting_band], extent, img_uncert_lower= uncerts_lower[:,:, idx][:,:,plotting_band],img_uncert_upper= uncerts_upper[:,:, idx][:,:,plotting_band],product_name=str1, pred_ticks= pred_ticks, pred_uncert_ticks = pred_ticks, figsize=(16, 7))
                        png_filename = product_name(inp_file=inp_file,out_path=out_path,date=date,dataset=dataset,sensor=sensor,ac_method=ac_method,product=key+'_'+str(current_wavelength),extension='.png',prefix='AQV')
                        plt.savefig(png_filename)
                else:
                    continue



    if not fix_projection_Rrs: 
        save_nc(inp_file,nc_filename,products,slices,overwrite,wvls_dict,uncerts_lower = uncerts_lower ,uncerts_upper = uncerts_upper)
        if save_nc_bool and overwrite: 
            print(f'Copying nc:: {nc_filename} to {nc_filename_pardees}')
            os.system(f'cp {nc_filename} {nc_filename_pardees}') #save_nc(inp_file,nc_filename,products,uncerts,slices,overwrite,wvls_dict)
        
        products, extent, (im_lon, im_lat)  = fix_projection(products,im_lon,im_lat,reproject=False,nearestNeighborInterp=False, sparse_resample=True)        
    if save_tif_bool:
        create_geotiff(products=rgb_enhance(rgb),im_lat=im_lat,im_lon=im_lon,filename=geotiff_filename.split('.tif')[0]+'_RGB.tif')
        create_geotiff(products=products,im_lat=im_lat,im_lon=im_lon,filename=geotiff_filename)

    return nc_filename if os.path.exists(nc_filename) else False
    
