"""
集中管理所有参数配置
可通过命令行或直接修改默认值配置
"""
import argparse

def get_config():
    parser = argparse.ArgumentParser(description='GraspNet配置')
    parser.add_argument('--run_time', type=int, default=100,
                        help='运行次数 [default: 100]')

    # ========== 模型参数 ==========
    parser.add_argument('--checkpoint_path', type=str, default='GraspData/checkpoint-rs.tar',
                        help='模型权重路径 (e.g. ./checkpoint-rs.tar)')
    parser.add_argument('--num_point', type=int, default=200000,
                        help='点云采样数量 [default: 200000]')
    parser.add_argument('--num_view', type=int, default=300,
                        help='多视角融合数量 [default: 300]')
    parser.add_argument('--collision_thresh', type=float, default=0.005, 
                        help='碰撞检测阈值')
    parser.add_argument('--voxel_size', type=float, default=0.005, 
                        help='碰撞检测体素大小')

    # ========== 可视化参数 ==========
    parser.add_argument('--visualize', action='store_false',
                        help='是否开启Open3D可视化')
    parser.add_argument('--vis_top_k', type=int, default=30,
                        help='可视化得分最高的K个抓取 [default: 10]')

    # ========== 硬件参数 ==========
    parser.add_argument('--gpu_id', type=str, default='0',
                        help='GPU设备ID [default: 0]')
    
    return parser.parse_args()

# 全局配置单例
cfgs = get_config()