import pandas as pd
import numpy as np
def resample_AERONET_sensor(Rrs,sensor,sensor_WAVELENGTHS=None,tol=5):
    # It takes high/sparse spectral AERONET Rrs measurements and resamples them using the OLI relative spectral response (RSR) so that the output Rrs values correspond to:
    if sensor_WAVELENGTHS is None:
        sensor_WAVELENGTHS = [443, 482, 561, 589, 655]
    interp_method = 'linear' 
    # Load OLI spectral response functions
    RSR = pd.read_csv(f'/tis/m2cross/scratch/f003/roshea/matchup_pipeline_dev_test/pipeline/postprocessing/resample/Rsr/{sensor}_rsr.csv', index_col=0).T
   
    # This loads AERONET Rrs values from the matchup file.
    # Convert wavelength columns to integers, so columns like "443.0" become 443.
    Rrs.columns = map(int, map(float, [column.replace('Lwn_f/Q[','').replace('nm]','').replace('Rrs_','') for column in Rrs.columns]))
    sensor_WAVELENGTHS = [sensor_wvl for sensor_wvl in sensor_WAVELENGTHS if (abs(Rrs.columns - sensor_wvl) < tol).any()]   
        
    # Fill missing wavelengths
    Rrs = Rrs.reindex(columns=np.arange(Rrs.columns.min(), Rrs.columns.max()+1))
    Rrs = Rrs.sort_index(axis=1).interpolate(method=interp_method, axis=1, limit_direction='both')
         
    # This creates a continuous 1-nm wavelength grid and interpolates missing Rrs values using quadratic interpolation by default.
    # Restrict RSR and Rrs to overlapping wavelengths
    if len(RSR.columns) != len(Rrs.columns):
        print(RSR.columns,Rrs.columns)
        from scipy.interpolate import interp1d

        # 1. Create an empty DataFrame to hold the newly interpolated RSRs
        RSR_aligned = pd.DataFrame(index=RSR.index, columns=Rrs.columns, dtype=float)

        for band in RSR.index:
            # Extract the x (wavelengths) and y (RSR values)
            x = RSR.columns.values.astype(float)
            y = RSR.loc[band].values.astype(float)
                            
            # Create a mask to filter out any NaNs in the original RSR data
            valid_mask = ~np.isnan(y)
                                        
                                            # If the band has valid data, interpolate it
            if valid_mask.sum() > 0:
                x_valid = x[valid_mask]
                y_valid = y[valid_mask]
                                                                            
                f_interp = interp1d(
                    x=x_valid, 
                    y=y_valid,
                    kind='linear',
                    bounds_error=False, 
                    fill_value=0.0  # Fills 0 for wavelengths outside the RSR range 
                    )
                # Evaluate the interpolation function at the Rrs integer wavelengths
                RSR_aligned.loc[band] = f_interp(Rrs.columns.values.astype(float))
            else:
                # If the whole row was NaN, fill with zeros
                RSR_aligned.loc[band] = 0.0

        RSR=RSR_aligned
    RSR = RSR.loc[:, (RSR.columns >= Rrs.columns.min()) & (RSR.columns <= Rrs.columns.max())]
    Rrs = Rrs.loc[:, (Rrs.columns >= RSR.columns.min()) & (Rrs.columns <= RSR.columns.max())]
            
    # This ensures both datasets cover the same wavelength range.
             
    # Spectrally resample AERONET Rrs to OLI bands
    Rrs = pd.concat([(Rrs * band_rsr).sum(1) / band_rsr.sum() for band_rsr in RSR.values], axis=1, keys=map(float, RSR.index))
              
    # So it computes the OLI-band weighted average of the AERONET spectrum.
               
    # Keep only the expected OLI bands
    closest_columns = []
    sensor_WAVELENGTHS_filtered = []
    for wvl in sensor_WAVELENGTHS:
        closest_idx = np.abs(np.array([int(Rrs_wvl) for Rrs_wvl in Rrs.columns]) - int(wvl)).argmin()
        if np.abs(Rrs.columns[closest_idx] - wvl) <tol:
            closest_columns.append(Rrs.columns[closest_idx])
            sensor_WAVELENGTHS_filtered.append(wvl)
    sensor_WAVELENGTHS = sensor_WAVELENGTHS_filtered
    print("Remaining wavelengths: ", sensor_WAVELENGTHS)
    closest_columns = list(set(closest_columns))

    Rrs = Rrs[closest_columns] # Rrs.sort_index(axis=1).iloc[:, :len(sensor_WAVELENGTHS)]
    Rrs = Rrs.sort_index(axis=1)            
                 
    # Check that the resulting wavelengths match OLI
    assert((abs(Rrs.columns.to_numpy() - np.array(sensor_WAVELENGTHS)) < 3).all()), Rrs.columns
                  
    # Makes sure the output bands are within 1 nm of: 443, 482, 561, 589, 655
    # Rename columns
    Rrs.columns = sensor_WAVELENGTHS
                   
    # Apply matchup filter
    return Rrs, Rrs.columns#[matchups_filter(folder_ac)]



