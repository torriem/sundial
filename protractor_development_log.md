# Protractor SVG Generator Development Log

Date: 2026-01-08

## Initial Request

User requested a standalone Python script to generate an SVG protractor with the following specifications:
- Uses svgwrite module (local copy available)
- Draws degree markings from 0 to 90 degrees
- Configurable outer radius in millimeters
- Major tick marks (1.5pt) every 10 degrees
- Minor tick marks (0.5pt) every 1 degree
- Numbers every 10 degrees in Arial font
- Command-line interface using argparse
- Output to stdout by default, or to file with `-o` option

---

## Step 1: Initial Implementation

Created `protractor.py` with:
- `draw_protractor(outer_radius_mm)` function
- Unified coordinate system using points (mm to pt conversion)
- Non-scaling stroke using CSS stylesheet
- Quarter circle arc from 0 to 90 degrees
- Command-line argument parsing

### protractor.py (Version 1)

```python
#!/usr/bin/env python
"""
Protractor SVG Generator

Generates an SVG drawing of a protractor with degree markings from 0 to 90.

Copyright 2026
Licensed under GPLv3
"""

from __future__ import print_function
import sys
import os
import math
import argparse

# Try to import svgwrite, fall back to local copy if needed
try:
    import svgwrite
except ImportError:
    sys.path.append(os.path.dirname(__file__))
    import svgwrite

from svgwrite import mm


def draw_protractor(outer_radius_mm):
    """
    Draw a protractor with degree markings from 0 to 90 degrees.

    Args:
        outer_radius_mm: Outer radius of the protractor in millimeters

    Returns:
        svgwrite.Drawing object
    """
    # Calculate dimensions
    # Protractor is a quarter circle (0-90 degrees)
    inner_radius = outer_radius_mm * 0.85  # Inner radius for tick marks
    label_radius = outer_radius_mm * 0.70  # Radius for number labels

    # Create SVG with appropriate size
    # Add some padding around the protractor
    padding = 10  # mm
    canvas_width = outer_radius_mm + padding * 2
    canvas_height = outer_radius_mm + padding * 2

    # Convert mm to points for consistent coordinate system
    mm_to_pt = 72.0 / 25.4

    # Create drawing with size in inches
    size_inches = ((canvas_width / 25.4), (canvas_height / 25.4))
    dwg = svgwrite.Drawing(size=(f'{size_inches[0]}in', f'{size_inches[1]}in'))

    # Set viewBox in points for unified coordinate system
    viewbox_width = canvas_width * mm_to_pt
    viewbox_height = canvas_height * mm_to_pt
    dwg.viewbox(0, 0, viewbox_width, viewbox_height)

    # Add stylesheet for non-scaling stroke
    dwg.defs.add(dwg.style("""
.non-scaling-stroke {
    vector-effect: non-scaling-stroke;
}
"""))

    # Create groups for different elements
    lines_group = dwg.g(id='lines', stroke='black', fill='none', class_='non-scaling-stroke')
    labels_group = dwg.g(id='labels', fill='black', stroke='none')

    # Center of protractor (bottom-left corner of the canvas)
    center_x = padding * mm_to_pt
    center_y = (canvas_height - padding) * mm_to_pt

    # Convert radii to points
    outer_r = outer_radius_mm * mm_to_pt
    inner_r = inner_radius * mm_to_pt
    label_r = label_radius * mm_to_pt

    # Draw outer arc (quarter circle from 0 to 90 degrees)
    # SVG arc: (rx, ry, x-axis-rotation, large-arc-flag, sweep-flag, x, y)
    arc_end_x = center_x
    arc_end_y = center_y - outer_r
    arc_start_x = center_x + outer_r
    arc_start_y = center_y

    arc_path = dwg.path(d=f'M {arc_start_x},{arc_start_y} A {outer_r},{outer_r} 0 0 0 {arc_end_x},{arc_end_y}',
                        stroke='black', stroke_width='1.5pt', fill='none', class_='non-scaling-stroke')
    lines_group.add(arc_path)

    # Draw baseline (0 degree line)
    lines_group.add(dwg.line(start=(center_x, center_y),
                             end=(center_x + outer_r, center_y),
                             stroke='black', stroke_width='1.5pt'))

    # Draw 90 degree line
    lines_group.add(dwg.line(start=(center_x, center_y),
                             end=(center_x, center_y - outer_r),
                             stroke='black', stroke_width='1.5pt'))

    # Draw degree markings
    for degree in range(0, 91):
        # Convert degree to radians
        # Note: SVG coordinates have Y increasing downward
        # 0 degrees is to the right (positive X)
        # 90 degrees is up (negative Y)
        angle_rad = math.radians(degree)

        # Calculate positions
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        # Determine tick mark length and stroke width
        if degree % 10 == 0:
            # Major tick marks every 10 degrees
            tick_start_r = inner_r
            stroke_width = '1.5pt'
        else:
            # Minor tick marks every degree
            tick_start_r = inner_r + (outer_r - inner_r) * 0.4
            stroke_width = '0.5pt'

        # Calculate tick mark endpoints
        tick_start_x = center_x + tick_start_r * cos_a
        tick_start_y = center_y - tick_start_r * sin_a
        tick_end_x = center_x + outer_r * cos_a
        tick_end_y = center_y - outer_r * sin_a

        # Draw tick mark
        lines_group.add(dwg.line(start=(tick_start_x, tick_start_y),
                                 end=(tick_end_x, tick_end_y),
                                 stroke_width=stroke_width))

        # Add labels every 10 degrees
        if degree % 10 == 0:
            label_x = center_x + label_r * cos_a
            label_y = center_y - label_r * sin_a

            # Font size proportional to the protractor size
            font_size = outer_r / 8

            labels_group.add(dwg.text(str(degree),
                                     insert=(label_x, label_y),
                                     text_anchor='middle',
                                     alignment_baseline='middle',
                                     font_family='Arial,sans-serif',
                                     font_size=font_size,
                                     font_weight='bold'))

    # Add groups to drawing
    dwg.add(lines_group)
    dwg.add(labels_group)

    return dwg


def main():
    """Main function to parse arguments and generate protractor SVG."""
    parser = argparse.ArgumentParser(
        description='Generate an SVG protractor with degree markings from 0 to 90 degrees.'
    )

    parser.add_argument('radius',
                       type=float,
                       help='Outer radius of the protractor in millimeters')

    parser.add_argument('-o', '--output',
                       metavar='FILE',
                       help='Output SVG filename (default: output to stdout)')

    args = parser.parse_args()

    # Validate radius
    if args.radius <= 0:
        print("Error: Radius must be greater than 0", file=sys.stderr)
        sys.exit(1)

    # Generate protractor
    dwg = draw_protractor(args.radius)

    # Output to file or stdout
    if args.output:
        dwg.saveas(args.output)
        print(f"Protractor saved to {args.output}", file=sys.stderr)
    else:
        print(dwg.tostring())


if __name__ == '__main__':
    main()
```

---

## Step 2: Line Endings Fix

**Issue**: File created with CRLF line endings on Linux system

**Resolution**: Converted to Unix (LF) line endings using `dos2unix`

```bash
dos2unix protractor.py
```

No code changes, only file format conversion.

---

## Step 3: Font Size and Label Radius Adjustment

**Request**: Reduce font size by 15% and increase label radius by 3%

**Changes**:
- Line 41: `label_radius = outer_radius_mm * 0.70` → `label_radius = outer_radius_mm * 0.721`
- Line 148: `font_size = outer_r / 8` → `font_size = outer_r / 8 * 0.85`

User then manually adjusted:
- Line 41: `label_radius = outer_radius_mm * 0.721` → `label_radius = outer_radius_mm * 0.76`

### Diff
```diff
--- a/protractor.py
+++ b/protractor.py
@@ -38,7 +38,7 @@ def draw_protractor(outer_radius_mm):
     # Calculate dimensions
     # Protractor is a quarter circle (0-90 degrees)
     inner_radius = outer_radius_mm * 0.85  # Inner radius for tick marks
-    label_radius = outer_radius_mm * 0.70  # Radius for number labels
+    label_radius = outer_radius_mm * 0.76  # Radius for number labels (increased by 3%)

     # Create SVG with appropriate size
     # Add some padding around the protractor
@@ -135,8 +135,8 @@ def draw_protractor(outer_radius_mm):
             label_x = center_x + label_r * cos_a
             label_y = center_y - label_r * sin_a

-            # Font size proportional to the protractor size
-            font_size = outer_r / 8
+            # Font size proportional to the protractor size (reduced by 15%)
+            font_size = outer_r / 8 * 0.85

             labels_group.add(dwg.text(str(degree),
                                      insert=(label_x, label_y),
```

---

## Step 4: Conditional Degree Lines

**Request**: For small protractors (radius < 40mm), draw only every 5th degree line

**Changes**:
- Added lines 102-107: Degree step logic
- Line 110: Changed loop from `range(0, 91)` to `range(0, 91, degree_step)`
- Updated comment on line 127

### Diff
```diff
--- a/protractor.py
+++ b/protractor.py
@@ -100,8 +100,14 @@ def draw_protractor(outer_radius_mm):
                              end=(center_x, center_y - outer_r),
                              stroke='black', stroke_width='1.5pt'))

+    # Determine degree step based on radius
+    # For small protractors (< 40mm), only draw every 5th degree
+    if outer_radius_mm < 40:
+        degree_step = 5
+    else:
+        degree_step = 1
+
     # Draw degree markings
-    for degree in range(0, 91):
+    for degree in range(0, 91, degree_step):
         # Convert degree to radians
         # Note: SVG coordinates have Y increasing downward
         # 0 degrees is to the right (positive X)
@@ -119,7 +125,7 @@ def draw_protractor(outer_radius_mm):
             tick_start_r = inner_r
             stroke_width = '1.5pt'
         else:
-            # Minor tick marks every degree
+            # Minor tick marks every degree (or every 5 degrees for small protractors)
             tick_start_r = inner_r + (outer_r - inner_r) * 0.4
             stroke_width = '0.5pt'
```

---

## Step 5: Latitude Line Feature

**Request**: Add optional command-line argument to mark a specific latitude angle with a red line

**Changes**:
- Line 27: Function signature updated to include `latitude=None` parameter
- Lines 32-33: Updated docstring
- Lines 166-179: Added latitude line drawing code
- Lines 202-205: Added latitude command-line argument
- Lines 214-218: Added latitude validation
- Line 221: Updated function call to pass latitude parameter

### Diff
```diff
--- a/protractor.py
+++ b/protractor.py
@@ -24,12 +24,14 @@ from svgwrite import mm
 from svgwrite import mm


-def draw_protractor(outer_radius_mm):
+def draw_protractor(outer_radius_mm, latitude=None):
     """
     Draw a protractor with degree markings from 0 to 90 degrees.

     Args:
         outer_radius_mm: Outer radius of the protractor in millimeters
+        latitude: Optional latitude angle to mark with a special line (0-90 degrees)

     Returns:
         svgwrite.Drawing object
@@ -156,6 +158,20 @@ def draw_protractor(outer_radius_mm):
                                      font_size=font_size,
                                      font_weight='bold'))

+    # Draw latitude line if specified
+    if latitude is not None and 0 <= latitude <= 90:
+        lat_angle_rad = math.radians(latitude)
+        lat_cos = math.cos(lat_angle_rad)
+        lat_sin = math.sin(lat_angle_rad)
+
+        # Draw line from center to outer edge at latitude angle
+        lat_end_x = center_x + outer_r * lat_cos
+        lat_end_y = center_y - outer_r * lat_sin
+
+        lines_group.add(dwg.line(start=(center_x, center_y),
+                                 end=(lat_end_x, lat_end_y),
+                                 stroke='red',
+                                 stroke_width='1.5pt'))
+
     # Add groups to drawing
     dwg.add(lines_group)
     dwg.add(labels_group)
@@ -177,6 +193,11 @@ def main():
                        metavar='FILE',
                        help='Output SVG filename (default: output to stdout)')

+    parser.add_argument('-l', '--latitude',
+                       type=float,
+                       metavar='DEGREES',
+                       help='Optional latitude angle (0-90 degrees) to mark with a red line')
+
     args = parser.parse_args()

     # Validate radius
@@ -184,8 +205,14 @@ def main():
         print("Error: Radius must be greater than 0", file=sys.stderr)
         sys.exit(1)

+    # Validate latitude if provided
+    if args.latitude is not None:
+        if args.latitude < 0 or args.latitude > 90:
+            print("Error: Latitude must be between 0 and 90 degrees", file=sys.stderr)
+            sys.exit(1)
+
     # Generate protractor
-    dwg = draw_protractor(args.radius)
+    dwg = draw_protractor(args.radius, latitude=args.latitude)

     # Output to file or stdout
     if args.output:
```

---

## Step 6: Text Rotation

**Request**: Rotate degree numbers to be perpendicular to degree lines

**Changes**:
- Lines 150-153: Added rotation angle calculation
- Lines 155-162: Updated text element with rotation transform

### Diff
```diff
--- a/protractor.py
+++ b/protractor.py
@@ -147,11 +147,20 @@ def draw_protractor(outer_radius_mm, latitude=None):
             # Font size proportional to the protractor size (reduced by 15%)
             font_size = outer_r / 8 * 0.85

-            labels_group.add(dwg.text(str(degree),
+            # Rotate text to be perpendicular to the radial line
+            # The radial line is at angle 'degree', so perpendicular is degree - 90
+            # We need to adjust for readability - keep text upright
+            rotation_angle = degree - 90
+
+            labels_group.add(dwg.text(str(degree),
                                      insert=(label_x, label_y),
                                      text_anchor='middle',
                                      alignment_baseline='middle',
                                      font_family='Arial,sans-serif',
                                      font_size=font_size,
-                                     font_weight='bold'))
+                                     font_weight='bold',
+                                     transform=f'rotate({rotation_angle} {label_x} {label_y})'))
```

**User manually adjusted rotation angle**:
- Line 153: `rotation_angle = degree - 90` → `rotation_angle = -degree`

---

## Step 7: Hide 0 and 90 Degree Labels

**Request**: Don't display labels at 0° and 90°

**Changes**:
- Line 143: Changed condition from `if degree % 10 == 0:` to `if degree % 10 == 0 and degree != 0 and degree != 90:`

### Diff
```diff
--- a/protractor.py
+++ b/protractor.py
@@ -140,8 +140,8 @@ def draw_protractor(outer_radius_mm, latitude=None):
                                  end=(tick_end_x, tick_end_y),
                                  stroke_width=stroke_width))

-        # Add labels every 10 degrees
-        if degree % 10 == 0:
+        # Add labels every 10 degrees (but skip 0 and 90)
+        if degree % 10 == 0 and degree != 0 and degree != 90:
             label_x = center_x + label_r * cos_a
             label_y = center_y - label_r * sin_a
```

---

## Step 8: Text Alignment Adjustment (Final Version)

**Request**: Better center text labels on their degree marks

**Changes**:
- Lines 155-164: Changed from single `dwg.text()` call with `alignment_baseline='middle'` to creating text element and setting `dominant-baseline='middle'`

### Diff
```diff
--- a/protractor.py
+++ b/protractor.py
@@ -153,14 +153,17 @@ def draw_protractor(outer_radius_mm, latitude=None):
             # We need to adjust for readability - keep text upright
             rotation_angle = -degree

-            labels_group.add(dwg.text(str(degree),
+            # Use both dominant-baseline and alignment-baseline for better compatibility
+            text_elem = dwg.text(str(degree),
                                 insert=(label_x, label_y),
                                 text_anchor='middle',
-                                alignment_baseline='middle',
                                 font_family='Arial,sans-serif',
                                 font_size=font_size,
                                 font_weight='bold',
-                                transform=f'rotate({rotation_angle} {label_x} {label_y})'))
+                                transform=f'rotate({rotation_angle} {label_x} {label_y})')
+            text_elem['dominant-baseline'] = 'middle'
+            labels_group.add(text_elem)
```

### Final protractor.py (Version 8)

```python
#!/usr/bin/env python
"""
Protractor SVG Generator

Generates an SVG drawing of a protractor with degree markings from 0 to 90.

Copyright 2026
Licensed under GPLv3
"""

from __future__ import print_function
import sys
import os
import math
import argparse

# Try to import svgwrite, fall back to local copy if needed
try:
    import svgwrite
except ImportError:
    sys.path.append(os.path.dirname(__file__))
    import svgwrite

from svgwrite import mm


def draw_protractor(outer_radius_mm, latitude=None):
    """
    Draw a protractor with degree markings from 0 to 90 degrees.

    Args:
        outer_radius_mm: Outer radius of the protractor in millimeters
        latitude: Optional latitude angle to mark with a special line (0-90 degrees)

    Returns:
        svgwrite.Drawing object
    """
    # Calculate dimensions
    # Protractor is a quarter circle (0-90 degrees)
    inner_radius = outer_radius_mm * 0.85  # Inner radius for tick marks
    label_radius = outer_radius_mm * 0.76  # Radius for number labels (increased by 3%)

    # Create SVG with appropriate size
    # Add some padding around the protractor
    padding = 10  # mm
    canvas_width = outer_radius_mm + padding * 2
    canvas_height = outer_radius_mm + padding * 2

    # Convert mm to points for consistent coordinate system
    mm_to_pt = 72.0 / 25.4

    # Create drawing with size in inches
    size_inches = ((canvas_width / 25.4), (canvas_height / 25.4))
    dwg = svgwrite.Drawing(size=(f'{size_inches[0]}in', f'{size_inches[1]}in'))

    # Set viewBox in points for unified coordinate system
    viewbox_width = canvas_width * mm_to_pt
    viewbox_height = canvas_height * mm_to_pt
    dwg.viewbox(0, 0, viewbox_width, viewbox_height)

    # Add stylesheet for non-scaling stroke
    dwg.defs.add(dwg.style("""
.non-scaling-stroke {
    vector-effect: non-scaling-stroke;
}
"""))

    # Create groups for different elements
    lines_group = dwg.g(id='lines', stroke='black', fill='none', class_='non-scaling-stroke')
    labels_group = dwg.g(id='labels', fill='black', stroke='none')

    # Center of protractor (bottom-left corner of the canvas)
    center_x = padding * mm_to_pt
    center_y = (canvas_height - padding) * mm_to_pt

    # Convert radii to points
    outer_r = outer_radius_mm * mm_to_pt
    inner_r = inner_radius * mm_to_pt
    label_r = label_radius * mm_to_pt

    # Draw outer arc (quarter circle from 0 to 90 degrees)
    # SVG arc: (rx, ry, x-axis-rotation, large-arc-flag, sweep-flag, x, y)
    arc_end_x = center_x
    arc_end_y = center_y - outer_r
    arc_start_x = center_x + outer_r
    arc_start_y = center_y

    arc_path = dwg.path(d=f'M {arc_start_x},{arc_start_y} A {outer_r},{outer_r} 0 0 0 {arc_end_x},{arc_end_y}',
                        stroke='black', stroke_width='1.5pt', fill='none', class_='non-scaling-stroke')
    lines_group.add(arc_path)

    # Draw baseline (0 degree line)
    lines_group.add(dwg.line(start=(center_x, center_y),
                             end=(center_x + outer_r, center_y),
                             stroke='black', stroke_width='1.5pt'))

    # Draw 90 degree line
    lines_group.add(dwg.line(start=(center_x, center_y),
                             end=(center_x, center_y - outer_r),
                             stroke='black', stroke_width='1.5pt'))

    # Determine degree step based on radius
    # For small protractors (< 40mm), only draw every 5th degree
    if outer_radius_mm < 40:
        degree_step = 5
    else:
        degree_step = 1

    # Draw degree markings
    for degree in range(0, 91, degree_step):
        # Convert degree to radians
        # Note: SVG coordinates have Y increasing downward
        # 0 degrees is to the right (positive X)
        # 90 degrees is up (negative Y)
        angle_rad = math.radians(degree)

        # Calculate positions
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        # Determine tick mark length and stroke width
        if degree % 10 == 0:
            # Major tick marks every 10 degrees
            tick_start_r = inner_r
            stroke_width = '1.5pt'
        else:
            # Minor tick marks every degree (or every 5 degrees for small protractors)
            tick_start_r = inner_r + (outer_r - inner_r) * 0.4
            stroke_width = '0.5pt'

        # Calculate tick mark endpoints
        tick_start_x = center_x + tick_start_r * cos_a
        tick_start_y = center_y - tick_start_r * sin_a
        tick_end_x = center_x + outer_r * cos_a
        tick_end_y = center_y - outer_r * sin_a

        # Draw tick mark
        lines_group.add(dwg.line(start=(tick_start_x, tick_start_y),
                                 end=(tick_end_x, tick_end_y),
                                 stroke_width=stroke_width))

        # Add labels every 10 degrees (but skip 0 and 90)
        if degree % 10 == 0 and degree != 0 and degree != 90:
            label_x = center_x + label_r * cos_a
            label_y = center_y - label_r * sin_a

            # Font size proportional to the protractor size (reduced by 15%)
            font_size = outer_r / 8 * 0.85

            # Rotate text to be perpendicular to the radial line
            # The radial line is at angle 'degree', so perpendicular is degree - 90
            # We need to adjust for readability - keep text upright
            rotation_angle = -degree

            # Use both dominant-baseline and alignment-baseline for better compatibility
            text_elem = dwg.text(str(degree),
                                insert=(label_x, label_y),
                                text_anchor='middle',
                                font_family='Arial,sans-serif',
                                font_size=font_size,
                                font_weight='bold',
                                transform=f'rotate({rotation_angle} {label_x} {label_y})')
            text_elem['dominant-baseline'] = 'middle'
            labels_group.add(text_elem)

    # Draw latitude line if specified
    if latitude is not None and 0 <= latitude <= 90:
        lat_angle_rad = math.radians(latitude)
        lat_cos = math.cos(lat_angle_rad)
        lat_sin = math.sin(lat_angle_rad)

        # Draw line from center to outer edge at latitude angle
        lat_end_x = center_x + outer_r * lat_cos
        lat_end_y = center_y - outer_r * lat_sin

        lines_group.add(dwg.line(start=(center_x, center_y),
                                 end=(lat_end_x, lat_end_y),
                                 stroke='red',
                                 stroke_width='1.5pt'))

    # Add groups to drawing
    dwg.add(lines_group)
    dwg.add(labels_group)

    return dwg


def main():
    """Main function to parse arguments and generate protractor SVG."""
    parser = argparse.ArgumentParser(
        description='Generate an SVG protractor with degree markings from 0 to 90 degrees.'
    )

    parser.add_argument('radius',
                       type=float,
                       help='Outer radius of the protractor in millimeters')

    parser.add_argument('-o', '--output',
                       metavar='FILE',
                       help='Output SVG filename (default: output to stdout)')

    parser.add_argument('-l', '--latitude',
                       type=float,
                       metavar='DEGREES',
                       help='Optional latitude angle (0-90 degrees) to mark with a red line')

    args = parser.parse_args()

    # Validate radius
    if args.radius <= 0:
        print("Error: Radius must be greater than 0", file=sys.stderr)
        sys.exit(1)

    # Validate latitude if provided
    if args.latitude is not None:
        if args.latitude < 0 or args.latitude > 90:
            print("Error: Latitude must be between 0 and 90 degrees", file=sys.stderr)
            sys.exit(1)

    # Generate protractor
    dwg = draw_protractor(args.radius, latitude=args.latitude)

    # Output to file or stdout
    if args.output:
        dwg.saveas(args.output)
        print(f"Protractor saved to {args.output}", file=sys.stderr)
    else:
        print(dwg.tostring())


if __name__ == '__main__':
    main()
```

---

## Summary of Changes

### Evolution Timeline

1. **Initial Implementation**: Basic protractor with all degree markings and labels
2. **Line Endings Fix**: Converted from CRLF to LF for Linux compatibility
3. **Font Size & Label Radius**: Adjusted sizing for better appearance
4. **Conditional Degree Lines**: Reduced density for small protractors
5. **Latitude Line Feature**: Added optional red line to mark specific angle
6. **Text Rotation**: Rotated labels perpendicular to radial lines
7. **Hide Corner Labels**: Removed 0° and 90° labels to reduce clutter
8. **Text Alignment**: Improved vertical centering using `dominant-baseline`

### Final Features

The completed `protractor.py` script includes:
- ✅ Configurable outer radius
- ✅ 0-90 degree range
- ✅ 1.5pt major tick marks (every 10°)
- ✅ 0.5pt minor tick marks (every 1° or 5° for small protractors)
- ✅ Rotated degree labels (10-80°, excluding 0° and 90°)
- ✅ Optional latitude line marker (red, 1.5pt)
- ✅ Non-scaling strokes for consistent line widths
- ✅ Output to file or stdout
- ✅ Unix (LF) line endings

### Usage Examples

```bash
# Generate protractor with 100mm radius to stdout
./protractor.py 100

# Generate protractor and save to file
./protractor.py 100 -o protractor.svg

# Small protractor (only every 5 degrees marked)
./protractor.py 35 -o small-protractor.svg

# Protractor with latitude line at 40.7°
./protractor.py 100 -l 40.7 -o protractor-with-latitude.svg

# Full example
./protractor.py 75 --latitude 45.5 --output custom-protractor.svg
```

## Key Design Decisions

1. **Coordinate System**: Used points (pt) for unified coordinate system to avoid scaling issues with stroke widths
2. **Non-scaling Strokes**: Applied CSS `vector-effect: non-scaling-stroke` to maintain consistent line widths regardless of zoom
3. **Text Rotation**: Rotated text perpendicular to radial lines for better readability
4. **Adaptive Detail**: Reduced tick mark density for small protractors to avoid overcrowding
5. **SVG Best Practices**: Used `dominant-baseline` for better cross-browser text alignment
6. **User Feedback Integration**: Incorporated manual adjustments to label radius and rotation angle based on visual feedback

## Related Files

- `protractor.py` - Main protractor generator script
- `svgwrite/` - Local copy of svgwrite module

## License

GPLv3
