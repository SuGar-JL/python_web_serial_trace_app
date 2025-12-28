"""
串口测试和诊断工具
用于测试串口连接和诊断访问问题
"""

import serial
import serial.tools.list_ports
import sys
import time


def list_ports():
    """列出所有可用的串口"""
    print("=" * 60)
    print("Available Serial Ports:")
    print("=" * 60)
    
    ports = list(serial.tools.list_ports.comports())
    
    if not ports:
        print("No serial ports found!")
        return []
    
    for i, port in enumerate(ports, 1):
        print(f"{i}. {port.device}")
        print(f"   Description: {port.description}")
        print(f"   Hardware ID: {port.hwid}")
        print()
    
    return [p.device for p in ports]


def test_port(port_name: str, baud_rate: int = 115200, timeout: float = 1.0) -> bool:
    """测试串口连接"""
    print(f"Testing port: {port_name} at {baud_rate} baud")
    print("-" * 40)
    
    try:
        # 尝试打开串口
        ser = serial.Serial(
            port=port_name,
            baudrate=baud_rate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=timeout,
            write_timeout=1.0
        )
        
        print(f"✓ Port opened successfully")
        print(f"  Settings: {ser.baudrate} baud, {ser.bytesize} data bits, "
              f"{ser.parity} parity, {ser.stopbits} stop bits")
        
        # 检查串口状态
        print(f"  Is open: {ser.is_open}")
        print(f"  In waiting: {ser.in_waiting}")
        
        # 尝试读取一些数据（最多等待timeout秒）
        print(f"  Reading data (timeout={timeout}s)...")
        start_time = time.time()
        data = ser.read(100)
        elapsed = time.time() - start_time
        
        if data:
            print(f"✓ Received {len(data)} bytes in {elapsed:.3f}s")
            print(f"  Data (hex): {data.hex()}")
        else:
            print(f"  No data received in {elapsed:.3f}s (this is normal if no device is connected)")
        
        # 关闭串口
        ser.close()
        print(f"✓ Port closed successfully")
        return True
        
    except serial.SerialException as e:
        print(f"✗ Serial error: {e}")
        return False
    except PermissionError as e:
        print(f"✗ Permission denied: {e}")
        print("  Hint: The port may be in use by another application")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False


def diagnose_port(port_name: str) -> dict:
    """诊断串口问题"""
    print(f"\nDiagnosing {port_name}...")
    print("-" * 40)
    
    diagnosis = {
        "port": port_name,
        "accessible": False,
        "issues": [],
        "recommendations": []
    }
    
    # 检查端口是否在设备管理器中存在
    ports = list(serial.tools.list_ports.comports())
    port_info = next((p for p in ports if p.device == port_name), None)
    
    if not port_info:
        diagnosis["issues"].append("Port not found in system")
        diagnosis["recommendations"].append("Check if the device is connected")
        return diagnosis
    
    diagnosis["description"] = port_info.description
    diagnosis["hwid"] = port_info.hwid
    
    # 判断是否为蓝牙端口
    is_bluetooth = "bluetooth" in port_info.description.lower() or "蓝牙" in port_info.description
    diagnosis["is_bluetooth"] = is_bluetooth
    
    if is_bluetooth:
        diagnosis["issues"].append("This is a Bluetooth serial port")
        diagnosis["recommendations"].append("Bluetooth ports may timeout when no device is connected")
        diagnosis["recommendations"].append("Ensure your Bluetooth device is paired and connected")
        diagnosis["recommendations"].append("Try using a physical USB-to-serial adapter instead")
    
    # 尝试打开端口
    try:
        ser = serial.Serial(port_name, timeout=0.1)
        diagnosis["accessible"] = True
        ser.close()
        print(f"✓ Port is accessible")
        
    except PermissionError:
        diagnosis["issues"].append("Port is in use by another application")
        diagnosis["recommendations"].append("Close any applications using this port")
        diagnosis["recommendations"].append("Check Device Manager -> Ports (COM & LPT)")
        print(f"✗ Port is locked by another process")
        
    except serial.SerialException as e:
        error_code = e.args[0] if e.args else "Unknown"
        diagnosis["issues"].append(f"Serial error: {error_code}")
        
        if "timeout" in str(e).lower() or error_code == "22":
            diagnosis["issues"].append("Port timeout error")
            diagnosis["recommendations"].append("The device may not be connected or powered on")
            diagnosis["recommendations"].append("Try a different port or physical device")
            print(f"✗ Port timeout - device may not be connected")
        else:
            print(f"✗ Serial error: {e}")
            
    except Exception as e:
        diagnosis["issues"].append(f"Unexpected error: {str(e)}")
        print(f"✗ Error: {e}")
    
    return diagnosis


def main():
    """主函数"""
    print("Serial Port Diagnostic Tool")
    print("=" * 60)
    
    # 列出所有端口
    available_ports = list_ports()
    
    if not available_ports:
        print("No serial ports available. Please connect a serial device.")
        return
    
    # 诊断指定的端口或所有端口
    if len(sys.argv) > 1:
        target_port = sys.argv[1]
        if target_port in available_ports:
            diag = diagnose_port(target_port)
            print_diagnosis(diag)
        else:
            print(f"Port {target_port} not found. Available ports: {available_ports}")
    else:
        # 测试每个端口
        print("\nTesting all available ports...")
        print("=" * 60)
        
        for port in available_ports:
            print(f"\n{'='*60}")
            test_port(port)
            time.sleep(0.5)  # 等待端口释放


def print_diagnosis(diag: dict):
    """打印诊断结果"""
    print("\nDiagnosis Results:")
    print("=" * 60)
    print(f"Port: {diag['port']}")
    if 'description' in diag:
        print(f"Description: {diag['description']}")
    if 'hwid' in diag:
        print(f"Hardware ID: {diag['hwid']}")
    
    print(f"Accessible: {'Yes' if diag['accessible'] else 'No'}")
    
    if diag['issues']:
        print("\nIssues found:")
        for issue in diag['issues']:
            print(f"  • {issue}")
    
    if diag['recommendations']:
        print("\nRecommendations:")
        for rec in diag['recommendations']:
            print(f"  → {rec}")


if __name__ == '__main__':
    main()
