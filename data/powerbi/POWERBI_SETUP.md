# Power BI setup for EarthScope

## 1. Load the data
Power BI Desktop: **Get data > Text/CSV**, then load every CSV in this folder.
All files are UTF-8. Dates are written as `YYYY-MM-DD` and datetimes as
`YYYY-MM-DD HH:MM:SS` (UTC) so Power BI detects their types automatically.

## 2. Relationships (Model view)
| From (many)                     | To (one)                    |
|---------------------------------|-----------------------------|
| earthquakes[date]               | dim_date[date]              |
| earthquakes[mag_category]       | dim_magnitude[mag_category] |
| earthquakes[depth_category]     | dim_depth[depth_category]   |
| earthquakes[region]             | dim_region[region]          |

Then select **dim_date > Mark as date table** using the `date` column.

## 3. Sort orders (Data view)
So categories don't sort alphabetically, use **Column tools > Sort by column**:
- dim_date[month_name]  -> sort by dim_date[month]
- dim_date[day_of_week] -> sort by dim_date[day_of_week_num]
- dim_magnitude[mag_category]   -> sort by dim_magnitude[sort_order]
- dim_depth[depth_category]     -> sort by dim_depth[sort_order]

## 4. Suggested DAX measures (on the earthquakes table)
```DAX
Total Events      = COUNTROWS ( earthquakes )
Avg Magnitude     = AVERAGE ( earthquakes[mag] )
Max Magnitude     = MAX ( earthquakes[mag] )
Avg Depth (km)    = AVERAGE ( earthquakes[depth] )
Total Energy (J)  = SUM ( earthquakes[energy_joules] )
Strong+ Events    = CALCULATE ( [Total Events], earthquakes[mag] >= 6 )
Strong+ Share     = DIVIDE ( [Strong+ Events], [Total Events] )
Events YoY %      =
    VAR prev = CALCULATE ( [Total Events], SAMEPERIODLASTYEAR ( dim_date[date] ) )
    RETURN DIVIDE ( [Total Events] - prev, prev )
```

## 5. Visual ideas (mirroring the Streamlit dashboard)
- **Map / Azure map**: latitude + longitude, size = mag, colour = depth_category
- **Line chart**: dim_date[year] vs [Total Events]
- **Column chart**: dim_magnitude[mag_category] vs [Total Events]
- **Bar chart**: top 15 earthquakes[region] by [Total Events]
- **Matrix**: dim_date[month_name] x dim_date[day_of_week] heatmap of [Total Events]
- **Scatter**: depth vs mag
- **Slicers**: year range, zone, mag_category, depth_category
- **Cards**: Total Events, Avg Magnitude, Max Magnitude, Strong+ Share
