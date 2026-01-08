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
