import open3d as o3d
import numpy as np
import os
import re

# Read the local PLY file
count = int(input("Enter the scene number (0-9): "))
x,y,z,rx,ry,rz = re.split(r'[,\s]+', input("Enter the x, y, z, rx, ry, rz "))
x, y, z = float(x)/1000, float(y)/1000, float(z)/1000  # Convert to float
file_path = f"GraspData/scene_{count}.ply"  # Adjust path if needed
if os.path.exists(file_path):
    # Try to load as point cloud
    pcd = o3d.io.read_point_cloud(file_path)
    
    # If point cloud is empty, try loading as mesh
    if len(np.asarray(pcd.points)) == 0:
        mesh = o3d.io.read_triangle_mesh(file_path)
        print(f"Loaded mesh with {len(mesh.triangles)} triangles")
        o3d.visualization.draw_geometries([mesh])
    else:
        print(f"Loaded point cloud with {len(pcd.points)} points")

        print(f"points shape: {np.asarray(pcd.points).shape}")
        print(np.asarray(pcd.points)[0:10])  # Print first 10 points for debugging
        # Create a red sphere at (x, y, z) position
        sphere = o3d.geometry.TriangleMesh.create_sphere(radius=0.005)
        sphere.translate([x, y, z])
        sphere.paint_uniform_color([0, 1, 0])  # Red color [R,G,B]
        sphere_pc = sphere.sample_points_uniformly(number_of_points=200)
        # Update the visualization to include the sphere
        # pcd_list = [pcd, sphere]
        pcd_list = [pcd]
        # Get Euler angles from user
        rx_rad, ry_rad, rz_rad = float(rx), float(ry), float(rz)  # Convert to float

        # Create an arrow
        arrow = o3d.geometry.TriangleMesh.create_arrow(
            cylinder_radius=0.002,
            cone_radius=0.004,
            cylinder_height=0.03,
            cone_height=0.01
        )

        # Convert Euler angles from degrees to radians
        # rx_rad, ry_rad, rz_rad = np.radians(rx), np.radians(ry), np.radians(rz)

        # Create rotation matrices for each axis
        R_x = np.array([
            [1, 0, 0],
            [0, np.cos(rx_rad), -np.sin(rx_rad)],
            [0, np.sin(rx_rad), np.cos(rx_rad)]
        ])
        R_y = np.array([
            [np.cos(ry_rad), 0, np.sin(ry_rad)],
            [0, 1, 0],
            [-np.sin(ry_rad), 0, np.cos(ry_rad)]
        ])
        R_z = np.array([
            [np.cos(rz_rad), -np.sin(rz_rad), 0],
            [np.sin(rz_rad), np.cos(rz_rad), 0],
            [0, 0, 1]
        ])

        # Combine rotations
        R = R_z @ R_y @ R_x

        # Apply rotation to the arrow
        arrow.rotate(R, center=[0, 0, 0])

        # Move arrow to the specified position
        arrow.translate([x, y, z])

        # Color the arrow
        arrow.paint_uniform_color([1, 0, 0])  # Red color

        # Add arrow to the visualization list
        #pcd_list.append(arrow)
        o3d.visualization.draw_geometries(pcd_list)
else:
    print(f"Error: File {file_path} does not exist.")