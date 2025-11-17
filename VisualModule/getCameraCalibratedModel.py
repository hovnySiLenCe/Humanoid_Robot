import pyrealsense2 as rs
import numpy as np
import open3d as o3d
import os
 
def create_point_cloud_from_rgbd():
    # 初始化RealSense
    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
    config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
 
    # config.enable_stream(rs.stream.depth, 848, 480, rs.format.z16, 30)
    # config.enable_stream(rs.stream.color, 1280, 720, rs.format.bgr8, 30)
    
    # 启动相机
    profile = pipeline.start(config)
    
    try:
        # 等待获取一帧有效的数据
        for _ in range(30):  # 等待相机预热
            frames = pipeline.wait_for_frames()
            
        # 获取深度和彩色图对齐器
        align = rs.align(rs.stream.color)
        aligned_frames = align.process(frames)
        
        # 获取对齐后的帧
        depth_frame = aligned_frames.get_depth_frame()
        color_frame = aligned_frames.get_color_frame()
        
        # 获取相机内参
        depth_intrin = depth_frame.profile.as_video_stream_profile().intrinsics
        
        # 将图像转换为numpy数组
        depth_image = np.asanyarray(depth_frame.get_data())
        color_image = np.asanyarray(color_frame.get_data())
        
        # 创建点云数据
        points = []
        colors = []
        depths = []
        
        # 遍历每个像素，计算其3D坐标
        for v  in range(depth_intrin.height):
            for u in range(depth_intrin.width):
                depth = depth_frame.get_distance(u, v)
                if depth > 0 and depth < 5.0:  # 过滤无效深度值和远处的点
                    # 使用相机内参将像素坐标转换为3D点
                    point = rs.rs2_deproject_pixel_to_point(depth_intrin, [u, v], depth)
                    points.append(point)
                    depths.append(depth)
                    
                    # 获取对应的颜色
                    color = color_image[v, u] / 255.0
                    colors.append([color[2], color[1], color[0]])  # BGR to RGB
        
        with open("points.txt", 'w') as f:
            for point, depth in zip(points, depths):
                f.write(f"{point}, {depth}\n")

        # print(points)
        # return None
        # 创建Open3D点云对象
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(np.array(points))
        pcd.colors = o3d.utility.Vector3dVector(np.array(colors))
        
        # 可选：对点云进行降噪
        pcd = pcd.voxel_down_sample(voxel_size=0.01)
        pcd, _ = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
        
        return pcd
        
    finally:
        pipeline.stop()
 
def visualize_point_cloud(pcd):
    # 创建坐标系 (红色X轴, 绿色Y轴, 蓝色Z轴)
    coordinate_frame = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.3)
    
    # 创建轴标签球体
    sphere_radius = 0.02
    x_label = o3d.geometry.TriangleMesh.create_sphere(radius=sphere_radius)
    y_label = o3d.geometry.TriangleMesh.create_sphere(radius=sphere_radius)
    z_label = o3d.geometry.TriangleMesh.create_sphere(radius=sphere_radius)
    
    # 设置球体位置和颜色
    x_label.translate([0.4, 0, 0])  # X轴末端
    x_label.paint_uniform_color([1, 0, 0])  # 红色 - X
    
    y_label.translate([0, 0.4, 0])  # Y轴末端
    y_label.paint_uniform_color([0, 1, 0])  # 绿色 - Y
    
    z_label.translate([0, 0, 0.4])  # Z轴末端
    z_label.paint_uniform_color([0, 0, 1])  # 蓝色 - Z
    
    # 可视化点云和坐标轴
    o3d.visualization.draw_geometries([pcd, coordinate_frame, x_label, y_label, z_label],
                                     window_name="点云与坐标轴 (红色球-X轴, 绿色球-Y轴, 蓝色球-Z轴)")
 
if __name__ == "__main__":
    # while True:
    # 创建点云
    point_cloud = create_point_cloud_from_rgbd()
    # 保存点云
    o3d.io.write_point_cloud("rgbd_point_cloud.pcd", point_cloud)
    print("Point cloud saved as rgbd_point_cloud.pcd")
    
    point_cloud = o3d.io.read_point_cloud("rgbd_point_cloud.pcd")
    # 可视化点云
    visualize_point_cloud(point_cloud)