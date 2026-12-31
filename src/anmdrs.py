import subprocess
import re
from datetime import datetime
import requests
import json
import time


device = {
    "name": "vyos_R1",
    "ip": "172.16.100.2",
    "reachability": "unknown",

    "interface": {
        "name": "eth4",
        "index": 2,
        "status": "unknown",
        "speed": None,
        "expected_speed": 4294,
        
        "in_errors": None,
        "out_errors": None,

        "previous_in_errors": None,
        "previous_out_errors": None,
        
        "in_error_delta": None,
        "out_error_delta": None,

        "expected_ip": "192.168.10.1/24",
        "configured_ip": None

    },

    "uptime": None,
    "previous_uptime": None,
    "reboot_detected": False,
    "cpu_usage": None,
    "memory_usage": None,


    "config_status": "unknown",
    "health_status": "unknown",
    "issues": [],
    "recommendations": [],
    "remediation_available": False,
    "remediation_action": None,
    "remediation_status": "NOT_ATTEMPTED",
    "remediation_blocked": False,
    "telemetry_valid": False
}
community = "YOUR_SNMP_COMMUNITY"
api_key = "YOUR_VYOS_API_KEY"

def check_reachability(ip):
    result = subprocess.run(
        ["ping", "-n", "1", ip],
        capture_output=True,
        text=True
    )

    response = result.stdout.upper()
    if "TTL" in response:
        return "UP"

    else:
        return "DOWN"

def check_interface_status(ip,index):
    oid= f"1.3.6.1.2.1.2.2.1.8.{index}"
    result = subprocess.run(
        ["snmpget","-v2c","-c",community,ip,oid],
        capture_output=True,
        text=True
    )
    response = result.stdout.lower()
    if "up(1)" in response:
        return "UP"
    elif "down(2)" in response:
        return "DOWN"
    else:
        return "UNKNOWN"

def get_interface_speed(ip,index):
    oid = f"1.3.6.1.2.1.2.2.1.5.{index}"
    result = subprocess.run(
        ["snmpget", "-v2c", "-c", community, ip, oid],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        return None

    response = result.stdout.strip()
    speed_txt = response.rsplit(":",1)[-1].strip()
    try:
        speed_bps = int(speed_txt)
    except ValueError:
        print("invalid speed value:", repr(speed_txt))
        return None
    speed_mbps = speed_bps // 1000000
    return speed_mbps

def get_error_counter(ip, oid):
    result = subprocess.run(
        ["snmpget", "-v2c", "-c", community, ip, oid],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        return None

    response= result.stdout.strip()
    counter_txt= response.rsplit(":", 1)[-1].strip()

    try:
        counter = int(counter_txt)

    except ValueError:
        print("Invalid counter value", repr(counter_txt))
        return None

    return counter

def update_error_deltas(interface):
    current_in = interface["in_errors"]
    current_out = interface["out_errors"]

    previous_in = interface["previous_in_errors"]
    previous_out = interface["previous_out_errors"]

    if current_in is not None:
        if previous_in is not None:
            if current_in >= previous_in:
                interface["in_error_delta"] = (current_in - previous_in)
            else:
                interface["in_error_delta"] = 0
        interface["previous_in_errors"] = current_in
    
    if current_out is not None:
        if previous_out is not None:
            if current_out >= previous_out:
                interface["out_error_delta"] = (current_out - previous_out)
            else:
                interface["out_error_delta"] = 0
        interface["previous_out_errors"] = current_out

def get_uptime(ip):
    oid = "1.3.6.1.2.1.1.3.0"

    result = subprocess.run(
        ["snmpget", "-v2c", "-c", community, ip, oid],
        capture_output=True,
        text=True

    )
    if result.returncode != 0:
        return None

    response = result.stdout

    match = re.search(r"\((\d+)\)", response)
    if match is None:
        return None

    uptime_ticks = int(match.group(1))
    uptime_seconds = uptime_ticks // 100

    return uptime_seconds

def format_uptime(uptime_seconds):
    days = uptime_seconds // 86400
    hours = (uptime_seconds % 86400) // 3600
    minutes = (uptime_seconds % 3600) //60
    seconds = uptime_seconds % 60

    return f"{days}d {hours}h {minutes}m {seconds}s"

def update_uptime(device):
    current_uptime = get_uptime(device["ip"])
    print("DEBUG current uptime:", current_uptime)
    print("DEBUG previous uptime:", device["previous_uptime"])
    
    if current_uptime is None:
        print("DEBUG uptime collection failed")
        return 
    previous_uptime = device["previous_uptime"]
    device["uptime"] = current_uptime

    if previous_uptime is not None:
        if current_uptime < previous_uptime:
            device["reboot_detected"] = True
            print("DEBUG REBOOT DETECTED")
        else:
            device["reboot_detected"] = False
    device["previous_uptime"] = current_uptime
    print("DEBUG reboot flag:", device["reboot_detected"])

    if device["uptime"] is not None:
        readable_uptime = format_uptime(device["uptime"])
        readable_prev_uptime = format_uptime(device["previous_uptime"])
        print(f"Uptime: {readable_uptime}")
        

def get_cpu_usage(ip):
    oid = "1.3.6.1.2.1.25.3.3.1.2"

    result = subprocess.run(
        ["snmpwalk", "-v2c", "-c", community, ip, oid],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        return None

    cpu_values = []

    for line in result.stdout.splitlines():
        if "INTEGER:" in line:
            cpu_text = line.rsplit("INTEGER:", 1)[-1].strip()
            try:
                cpu_value = int(cpu_text)
                cpu_values.append(cpu_value)

            except ValueError:
                print("Invalid CPU value:", repr(cpu_text))

    if len(cpu_values) == 0:
        return None
        
    average_cpu = sum(cpu_values) / len(cpu_values)
    print(cpu_values)
    return round(average_cpu, 1)

def get_memory_usage(ip):

    total_memory_oid = "1.3.6.1.4.1.2021.4.5.0"
    available_memory_oid = "1.3.6.1.4.1.2021.4.6.0"

    total_result = subprocess.run(
        ["snmpget", "-v2c", "-c", community, ip, total_memory_oid],
        capture_output=True,
        text=True
    )

    available_result = subprocess.run(
        ["snmpget", "-v2c", "-c", community, ip, available_memory_oid],
        capture_output=True,
        text=True
    )
    if (total_result.returncode != 0 or available_result.returncode != 0 ):
        return None

    total_response = total_result.stdout.strip()
    available_response = available_result.stdout.strip()

    total_txt = total_response.rsplit(":",1)[-1].strip()
    available_txt = available_response.rsplit(":",1)[-1].strip()

    try:
        total_memory = int(total_txt.split()[0])
        available_memory = int(available_txt.split()[0])

    except ValueError:
        return None

    used_memory = total_memory - available_memory
    memory_percent =(used_memory / total_memory)*100

    return round(memory_percent,1)

def evaluate_health(device):
    warning_issues = []
    critical_issues = []
    if device["reachability"] == "DOWN":
        device["health_status"] = "CRITICAL"
        critical_issues.append("Device is unreachable")
        device["issues"] = critical_issues
        return

    if device["interface"]["status"] =="DOWN":
        critical_issues.append("Interface is DOWN")

    if (device["interface"]["speed"] is not None and device["interface"]["speed"] < device["interface"]["expected_speed"]):
        warning_issues.append("interface speed below expected value")

    if device["interface"]["in_error_delta"] is not None:
        if device["interface"]["in_error_delta"] > 0:
            warning_issues.append("input errors increasing")

    if device["interface"]["out_error_delta"] is not None:
        if device["interface"]["out_error_delta"] > 0:
            warning_issues.append("output errors increasing")

    if device["reboot_detected"]:
        warning_issues.append("device reboot detected")

    if device["cpu_usage"] is not None:
        if device["cpu_usage"] >= 90:
            critical_issues.append("CPU utilization is CRITICAL")
        elif device["cpu_usage"] >= 75:
            warning_issues.append("CPU utilization is high")

    if device["memory_usage"] is not None:
        if device["memory_usage"] >= 90:
            critical_issues.append("MEMORY utilization is CRITICAL")
        elif device["memory_usage"] >=75:
            warning_issues.append("MEMORY utilization is HIGH")

    if device["config_status"] == "MISMATCH":
        warning_issues.append("interface configuration mismatch")

    device["issues"] = critical_issues + warning_issues
    if len(critical_issues) > 0:
        device["health_status"] = "CRITICAL"
    elif len(warning_issues) > 0:
        device["health_status"] = "WARNING"
    else:
        device["health_status"] = "HEALTHY"

def log_metrics(device):
    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    uptime_text = "N/A"

    if device["uptime"] is not None:
        uptime_text = format_uptime(
            device["uptime"]
        
        )

    message = (
        f"{timestamp} | "
        f"{device['name']} | "
        f"TelemetryValid={device['telemetry_valid']} | "
        f"Reachability={device['reachability']} | "
        f"Interface={device['interface']['status']} | "
        f"Speed={device['interface']['speed']}Mbps | "
        f"InErrDelta={device['interface']['in_error_delta']} | "
        f"OutErrDelta={device['interface']['out_error_delta']} | "
        f"Uptime={uptime_text} | "
        f"CPU={device['cpu_usage']} | "
        f"Memory={device['memory_usage']} | "

        f"Health={device['health_status']}"

                        
    )

    with open(
        "metrics.log", "a"
    ) as log_file:
        log_file.write(
            message + "\n"
        )

def log_events(device):
    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"

    )
    if len(device["issues"]) == 0:
        return

    for issue in device["issues"]:
        message=(
            f"{timestamp} | "
            f"{device['health_status']} | "
            f"{device['name']} | "
            f"{issue}"
        )
        with open(
            "events.log", "a"
        ) as log_file:
            log_file.write(
                message + "\n"
            )

def get_interface_config(device):
    url = f"https://{device['ip']}/retrieve"
    interface_name = device["interface"]["name"]

    command = {
        "op": "showConfig",
        "path": ["interfaces", "ethernet", interface_name]
    }

    payload = {
        "data": json.dumps(command),
        "key": api_key
    }
    try:
        response = requests.post(
            url,
            data= payload,
            verify=False
    )
    except requests.exceptions.RequestException as error:
        print(f"API unavailable: {error}")
        return None

    if response.status_code != 200:
        return None
    try:
        result = response.json()
    except ValueError:
        return None
    if not result["success"]:
        return None

    return result["data"]

def process_interface_config(device,config):
    if config is None:
        device["config_status"] = "UNKNOWN"
        return
    addresses = config.get("address")
    if isinstance(addresses, list) and len(addresses) > 0:
        device["interface"]["configured_ip"] = addresses[0]
    elif isinstance(addresses, str):
        device["interface"]["configured_ip"] = addresses
    else:
        device["interface"]["configured_ip"] = None

    if (device["interface"]["configured_ip"] == device["interface"]["expected_ip"]):
        device["config_status"] = "MATCH"
    else:
        device["config_status"] = "MISMATCH"

def diagnose_issues(device):
    recommendations = []
    for issue in device["issues"]:
        if issue == "Device is unreachable":
            recommendations.append("Investigate device power,management connectivity and network path to the device")
        elif needs_interface_config_check(issue):
            recommendations.append("Check physical link, cable, connected peer and interface state")
            recommendations.append("Inspect interface configuration using API if the physical path appears normal")
        elif issue == "interface speed below expected value":
            recommendations.append("Check speed/duplex negotiation and physical link")
        elif issue == "input errors increasing":
            recommendations.append("Inspect cable. port, signal quality and RX statistics")
        elif issue == "output errors increasing":
            recommendations.append("Inspect TX path, port condition and interface statistics")
        elif issue == "CPU utilization is HIGH":
            recommendations.append("Investigate processes and sustained CPU load")
        elif issue == "CPU utilization is CRITICAL":
            recommendations.append("Investigate processes and sustained CPU load")
        elif issue == "MEMORY utilization is HIGH":
            recommendations.append("Investigate memory consumption")
        elif issue == "MEMORY utilization is CRITICAL":
            recommendations.append("Investigate memory consumption")
        elif issue == "device reboot detected":
            recommendations.append("investigate reason for device reboot")
    return recommendations



def check_interface_configuration(device):
    config = get_interface_config(device)
    process_interface_config(device,config)

def needs_interface_config_check(issue):
    config_related_issues = [
        "Interface is DOWN",
        "interface configuration mismatch"
    ]

    return issue in config_related_issues

def plan_remediation(device):
    device["remediation_available"] = False
    device["remediation_action"] = None
    if device["reachability"] != "UP":
        return

    if device["config_status"] == "MISMATCH":
        device["remediation_available"] = True
        device["remediation_action"] = (
            f"Change {device['interface']['name']} IP "
            f"from {device['interface']['configured_ip']} "
            f"to {device['interface']['expected_ip']}"
        )
    if device["remediation_available"]:
        print("Remediation available")
        print( device ["remediation_action"])
    else:
        print("No automatic remediation available")

def remediate_interface_ip(device):
    if not AUTO_REMEDIATE:
        print("Dry-run mode: remediation not applied")
        return False

    if device["config_status"] != "MISMATCH":
        return False
    url = f"https://{device['ip']}/configure"

    interface_name = device["interface"]["name"]
    expected_ip = device["interface"]["expected_ip"]
    configured_ip = device["interface"]["configured_ip"]

    delete_command = {
        "op": "delete",
        "path": ["interfaces", "ethernet", interface_name, "address", configured_ip]
    }
    set_command = {
        "op": "set",
        "path": ["interfaces", "ethernet", interface_name, "address", expected_ip]
    }
    delete_payload = {
        "data": json.dumps(delete_command),
        "key": api_key
    }
    set_payload = {
        "data": json.dumps(set_command),
        "key": api_key
    }

    delete_response= requests.post(
        url,
        data=delete_payload,
        verify=False
    )
    if delete_response.status_code != 200:
        return False
    delete_result = delete_response.json()

    if not delete_result["success"]:
        return False

    set_response= requests.post(
        url,
        data=set_payload,
        verify=False
    )
    if set_response.status_code != 200:
        return False
    set_result = set_response.json()
    if not set_result["success"]:
        return False
    return True

def save_configuration(device):
    url = f"https://{device['ip']}/config-file"
    command = {
        "op": "save"
    }
    payload = {
        "data": json.dumps(command),
        "key": api_key
    }
    response = requests.post(
        url,
        data = payload,
        verify=False
    )
    if response.status_code != 200:
        return False
    result = response.json()
    return result["success"]

def log_remediation(device,message):
    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    log_message = (
        f"{timestamp} | "
        f"{device['name']} | "
        f"REMEDIATION | "
        f"{message}"
    )
    with open(
        "events.log",
        "a"
    ) as log_file:
        log_file.write(
            log_message + "\n"
        )

def verify_operational_health(device):
    device["reachability"] = check_reachability(device["ip"])

    if device["reachability"] != "UP":
        device["telemetry_valid"] = False
        return False
    index = device["interface"]["index"]
    device["interface"]["status"] = check_interface_status(device["ip"],index)
    if device["interface"]["status"] != "UP":
        return False
    return True

def remediation_failure(device, status, message):
    device["remediation_status"] = status
    device["remediation_blocked"] = True
    log_remediation(device, message)
    return False

def execute_remediation(device):
    #preserve proposed action
    action = device["remediation_action"]
    device["remediation_status"] = "EXECUTING"

    #1. Execute configuration change
    log_remediation(device, f"Attempting remediation: {action}")
    success = remediate_interface_ip(device)
    if not success:
        #Execution outcome may be uncertain
        device["config_status"] = "UNKNOWN"
        check_interface_configuration(device)
        return remediation_failure(
        device,
        "EXECUTION_UNCONFIRMED",
        f"Execution not confirmed."
        f"Configuration status: "
        f"{device['config_status']}"
    )

    #2. Verify configuration
    device["config_status"] = "UNKNOWN"
    check_interface_configuration(device)
    if device["config_status"] == "MISMATCH":
        return remediation_failure(
            device,
            "VERIFICATION_FAILED",
            "Configuration mismatch remains after remediation"
        )
    if device["config_status"] != "MATCH":
        return remediation_failure(
            device,
            "VERIFICATION_UNKNOWN",
            "Unable to verify configuration after remediation"
        )

    #3. Verify operational health
    operational = verify_operational_health(device)
    if not operational:
        return remediation_failure(
            device,
            "OPERATIONAL_CHECK_FAILED",
            "Post-remediation operational checks failed"
        )
    #4. save configuration
    saved = save_configuration(device)
    if not saved:
        return remediation_failure(
            device,
            "SAVE_UNCONFIRMED",
            "Running configuration corrected , "
            "but persistence not confirmed"
        )
    #5. Record success
    device["remediation_status"] = "SUCCESS"
    device["remediation_blocked"] = False
    log_remediation(
        device,
        f"Remediation successful: {action}"
    )
    return True
 


 


CONFIG_AUDIT_INTERVAL = 300
last_config_check = None  
AUTO_REMEDIATE=False



    
while True:
    # 1. REACHABILITY
    device["reachability"] = check_reachability(device["ip"])

    device["telemetry_valid"] = False

    # 2. SNMP COLLECTION
    if device["reachability"] == "UP":
        index = device["interface"]["index"]
        device["interface"]["status"] = check_interface_status(device["ip"], index)
        device["interface"]["speed"] = get_interface_speed(device["ip"], index)
        in_error_oid = f"1.3.6.1.2.1.2.2.1.14.{index}"
        out_error_oid = f"1.3.6.1.2.1.2.2.1.20.{index}"
        device["interface"]["in_errors"] = get_error_counter(device["ip"], in_error_oid)
        device["interface"]["out_errors"]= get_error_counter(device["ip"], out_error_oid)
        update_error_deltas(device["interface"])
        update_uptime(device)
        device["cpu_usage"] = get_cpu_usage(device["ip"])
        device["memory_usage"] = get_memory_usage(device["ip"])
        device["telemetry_valid"] = True

    else:
        print("Device unreachable: SNMP collection skipped")

    # 3. INITIAL HEALTH EVALUATION
    evaluate_health(device)

    # 4. DIAGNOSIS
    device["recommendations"] = diagnose_issues(device)

        #5. API INVESTIGATION
        # A. Event driven investigation
    api_check_needed = False
    periodic_audit_due = False
    if device["reachability"] == "UP":
        for issue in device["issues"]:
            if needs_interface_config_check(issue):
                api_check_needed = True
                break

        # B. Periodic configuration audit
        current_time = time.monotonic()
        periodic_audit_due = (
            last_config_check is None
            or
            current_time - last_config_check >= CONFIG_AUDIT_INTERVAL
        )
        # C. Execute API investigation
        if (device["reachability"] == "UP" and (api_check_needed or periodic_audit_due)):
            if api_check_needed:
                print("API trigger: interface issue detected")
            if periodic_audit_due:
                print("API trigger: Periodic configuration audit")
            
            check_interface_configuration(device)
            last_config_check = time.monotonic()
            #API MAY HAVE DISCOVERED A MISMATCH
            evaluate_health(device)
            device["recommendations"] = diagnose_issues(device)

            # 6. PLAN POSSIBLE REMEDIATION
            plan_remediation(device)

            # 7. OPTIONAL REMEDIATION
            if device["remediation_available"]:
                if not AUTO_REMEDIATE:
                    device["remediation_status"] = "BLOCKED"
                    print("Automatic remediation not authorized")
                    print(
                        f"Proposed action: "
                        f"{device['remediation_action']}"
                    )
                elif device["remediation_blocked"]:
                    print(
                        "Remediation blocked: "
                        "Previous outcome requires investigation"
                    )
                elif device["reachability"] != "UP":
                    print("Remediation blocked: Device unreachable")
                else:
                    execute_remediation(device)
                    #re-evaluate regardless of outcome
                    evaluate_health(device)
                    device["recommendations"] = diagnose_issues(device)
                    plan_remediation(device)

    #8. Logging
    log_metrics(device)
    log_events(device)

    #9. Console Report
    print(
        f"{device["name"]} | "
        f"Health: {device['health_status']} | "
        f"Reachability: {device['reachability']} | "
        f"Config status: {device['config_status']} | "
        f"Configured IP: {device['interface']['configured_ip']} | "
        f"Expected IP: {device['interface']['expected_ip']}"
    )
    print(
        f"Remediation status: "
        f"{device['remediation_status']}"
    )
    if device["issues"]:
        print("Issues")
        for issue in device["issues"]:
            print(f"- {issue}")
    if device["recommendations"]:
        print("Recommendations:")
        for recommendation in device["recommendations"]:
            print(f"- {recommendation}")
    print("-" *60)

    #10. wait before next cycle
    time.sleep(60)
