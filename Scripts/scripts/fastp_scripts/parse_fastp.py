import json
import glob
import pandas as pd

# List of all trimmed folders and their origin
folders = {
    'goose': 'goose_trimmed',
    'bison': 'bison_trimmed',
    'cattle': 'cattle_trimmed',
    'chicken': 'chicken_trimmed',
    'human': 'human_trimmed',
    'flooding': 'flooding_trimmed',
    'lake': 'lake_trimmed',
    'lake_testing': 'lake_testing_trimmed',
    'sewage_eff': 'sewage_eff_trimmed',
    'sewage_inf': 'sewage_inf_trimmed',
    'swine': 'swine_trimmed',
}

rows = []

for origin, folder in folders.items():
    # Find all JSON report files in this folder
    json_files = glob.glob(f'/home/eccc_gialy/shared/{folder}/*_report.json')
    
    for json_file in json_files:
        with open(json_file) as f:
            data = json.load(f)
        
        sample = json_file.split('/')[-1].replace('_report.json', '')
        reads_before = data['summary']['before_filtering']['total_reads']
        reads_after = data['summary']['after_filtering']['total_reads']
        
        rows.append({
            'Sample': sample,
            'Origin': origin,
            'Reads before trimming': reads_before,
            'Reads after trimming': reads_after
        })

# Build the table
df = pd.DataFrame(rows)
df = df.sort_values(by=['Origin', 'Sample'])

# Add quality assessment columns
df['reads_kept_%'] = (df['Reads after trimming'] / df['Reads before trimming'] * 100).round(2)
df['reads_lost'] = df['Reads before trimming'] - df['Reads after trimming']

# Export to CSV
df.to_csv('/home/eccc_gialy/shared/fastp_summary.csv', index=False)
print(df)
print(f'\nTotal samples: {len(df)}')