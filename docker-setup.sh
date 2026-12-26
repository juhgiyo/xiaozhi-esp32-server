#!/bin/sh
# Script author: @VanillaNahida
# Downloads the files this project needs and creates the directories
# Supports only x86 Ubuntu for now. Other systems are untested

# Interrupt handler
handle_interrupt() {
    echo ""
    echo "Installation interrupted by the user (Ctrl+C or Esc)"
    echo "To install again, rerun this script"
    exit 1
}

# Handle Ctrl+C
trap handle_interrupt SIGINT

# Handle the Esc key
# Save the terminal settings
old_stty_settings=$(stty -g)
# Make the terminal respond immediately, without echo
stty -icanon -echo min 1 time 0

# Watch for the Esc key in the background
(while true; do
    read -r key
    if [[ $key == $'\e' ]]; then
        # Esc was pressed, so trigger the interrupt handler
        kill -SIGINT $$
        break
    fi
done) &

# Restore the terminal settings on exit
trap 'stty "$old_stty_settings"' EXIT


# Print the colored banner
echo -e "\e[1;32m"  # Set the color to bright green
cat << "EOF"
Script author: 香草味的纳西妲喵 on Bilibili
 __      __            _  _  _            _   _         _      _      _        
 \ \    / /           (_)| || |          | \ | |       | |    (_)    | |       
  \ \  / /__ _  _ __   _ | || |  __ _    |  \| |  __ _ | |__   _   __| |  __ _ 
   \ \/ // _` || '_ \ | || || | / _` |   | . ` | / _` || '_ \ | | / _` | / _` |
    \  /| (_| || | | || || || || (_| |   | |\  || (_| || | | || || (_| || (_| |
     \/  \__,_||_| |_||_||_||_| \__,_|   |_| \_| \__,_||_| |_||_| \__,_| \__,_|                                                                                                                                                                                                                               
EOF
echo -e "\e[0m"  # Reset the color
echo -e "\e[1;36m  Xiaozhi server full deployment installer Ver 0.2, updated August 20, 2025 \e[0m\n"
sleep 1



# Check for whiptail and install it if missing
check_whiptail() {
    if ! command -v whiptail &> /dev/null; then
        echo "Installing whiptail..."
        apt update
        apt install -y whiptail
    fi
}

check_whiptail

# Show the confirmation dialog
whiptail --title "Confirm installation" --yesno "The Xiaozhi server will be installed. Continue?" \
  --yes-button "Continue" --no-button "Exit" 10 50

# Act on the user's choice
case $? in
  0)
    ;;
  1)
    exit 1
    ;;
esac

# Check for root privileges
if [ $EUID -ne 0 ]; then
    whiptail --title "Permission error" --msgbox "Please run this script as root" 10 50
    exit 1
fi

# Check the operating system
if [ -f /etc/os-release ]; then
    . /etc/os-release
    if [ "$ID" != "debian" ] && [ "$ID" != "ubuntu" ]; then
        whiptail --title "System error" --msgbox "This script only supports Debian and Ubuntu" 10 60
        exit 1
    fi
else
    whiptail --title "System error" --msgbox "Could not identify the operating system. This script only supports Debian and Ubuntu" 10 60
    exit 1
fi

# Download a configuration file
check_and_download() {
    local filepath=$1
    local url=$2
    if [ ! -f "$filepath" ]; then
        if ! curl -fL --progress-bar "$url" -o "$filepath"; then
            whiptail --title "Error" --msgbox "Failed to download ${filepath}" 10 60
            exit 1
        fi
    else
        echo "${filepath} already exists, skipping download"
    fi
}

# Check whether the server is already installed
check_installed() {
    # Check that the directory exists and is not empty
    if [ -d "/opt/xiaozhi-server/" ] && [ "$(ls -A /opt/xiaozhi-server/)" ]; then
        DIR_CHECK=1
    else
        DIR_CHECK=0
    fi
    
    # Check that the container exists
    if docker inspect xiaozhi-esp32-server > /dev/null 2>&1; then
        CONTAINER_CHECK=1
    else
        CONTAINER_CHECK=0
    fi
    
    # Both checks passed
    if [ $DIR_CHECK -eq 1 ] && [ $CONTAINER_CHECK -eq 1 ]; then
        return 0  # Installed
    else
        return 1  # Not installed
    fi
}

# Upgrade
if check_installed; then
    if whiptail --title "Existing installation" --yesno "The Xiaozhi server is already installed. Upgrade it?" 10 60; then
        # The user chose to upgrade, so clean up first
        echo "Starting the upgrade..."
        
        # Stop and remove all docker-compose services
        docker compose -f /opt/xiaozhi-server/docker-compose_all.yml down
        
        # Stop and remove specific containers, which may not exist
        containers=(
            "xiaozhi-esp32-server"
            "xiaozhi-esp32-server-web"
            "xiaozhi-esp32-server-db"
            "xiaozhi-esp32-server-redis"
        )
        
        for container in "${containers[@]}"; do
            if docker ps -a --format '{{.Names}}' | grep -q "^${container}$"; then
                docker stop "$container" >/dev/null 2>&1 && \
                docker rm "$container" >/dev/null 2>&1 && \
                echo "Removed container: $container"
            else
                echo "Container does not exist, skipping: $container"
            fi
        done
        
        # Remove specific images, which may not exist
        images=(
            "ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:server_latest"
            "ghcr.nju.edu.cn/xinnan-tech/xiaozhi-esp32-server:web_latest"
        )
        
        for image in "${images[@]}"; do
            if docker images --format '{{.Repository}}:{{.Tag}}' | grep -q "^${image}$"; then
                docker rmi "$image" >/dev/null 2>&1 && \
                echo "Removed image: $image"
            else
                echo "Image does not exist, skipping: $image"
            fi
        done
        
        echo "Cleanup complete"
        
        # Back up the existing configuration file
        mkdir -p /opt/xiaozhi-server/backup/
        if [ -f /opt/xiaozhi-server/data/.config.yaml ]; then
            cp /opt/xiaozhi-server/data/.config.yaml /opt/xiaozhi-server/backup/.config.yaml
            echo "Backed up the existing configuration file to /opt/xiaozhi-server/backup/.config.yaml"
        fi
        
        # Download the latest configuration files
        check_and_download "/opt/xiaozhi-server/docker-compose_all.yml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml"
        check_and_download "/opt/xiaozhi-server/data/.config.yaml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/config_from_api.yaml"
        
        # Start the Docker services
        echo "Starting the latest version..."
        # Mark the upgrade as done so the later download step is skipped
        UPGRADE_COMPLETED=1
        docker compose -f /opt/xiaozhi-server/docker-compose_all.yml up -d
    else
          whiptail --title "Upgrade skipped" --msgbox "Upgrade canceled. The current version will be kept." 10 60
          # Skip the upgrade and continue with the installation
    fi
fi


# Check for curl
if ! command -v curl &> /dev/null; then
    echo "------------------------------------------------------------"
    echo "curl not found, installing..."
    apt update
    apt install -y curl
else
    echo "------------------------------------------------------------"
    echo "curl is already installed, skipping"
fi

# Check for Docker
if ! command -v docker &> /dev/null; then
    echo "------------------------------------------------------------"
    echo "Docker not found, installing..."
    
    # Use a mirror in mainland China instead of the official source
    DISTRO=$(lsb_release -cs)
    MIRROR_URL="https://mirrors.aliyun.com/docker-ce/linux/ubuntu"
    GPG_URL="https://mirrors.aliyun.com/docker-ce/linux/ubuntu/gpg"
    
    # Install basic dependencies
    apt update
    apt install -y apt-transport-https ca-certificates curl software-properties-common gnupg
    
    # Create the keyring directory and add the mirror's key
    mkdir -p /etc/apt/keyrings
    curl -fsSL "$GPG_URL" | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    
    # Add the mirror
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] $MIRROR_URL $DISTRO stable" \
        > /etc/apt/sources.list.d/docker.list
    
    # Add the official key as a fallback in case the mirror's key fails verification
    apt-key adv --keyserver keyserver.ubuntu.com --recv-keys 7EA0A9C3F273FCD8 2>/dev/null || \
    echo "Warning: some keys could not be added. Continuing with the installation..."
    
    # Install Docker
    apt update
    apt install -y docker-ce docker-ce-cli containerd.io
    
    # Start the service
    systemctl start docker
    systemctl enable docker
    
    # Check that the installation succeeded
    if docker --version; then
        echo "------------------------------------------------------------"
        echo "Docker installed!"
    else
        whiptail --title "Error" --msgbox "Docker installation failed. Check the log." 10 50
        exit 1
    fi
else
    echo "Docker is already installed, skipping"
fi

# Docker registry mirror settings
MIRROR_OPTIONS=(
    "1" "Xuanyuan (recommended in mainland China)"
    "2" "Tencent Cloud"
    "3" "USTC"
    "4" "NetEase 163"
    "5" "Huawei Cloud"
    "6" "Alibaba Cloud"
    "7" "Custom mirror"
    "8" "Skip"
)

MIRROR_CHOICE=$(whiptail --title "Docker registry mirror" --menu "Choose the Docker registry mirror to use" 20 60 10 \
"${MIRROR_OPTIONS[@]}" 3>&1 1>&2 2>&3) || {
    echo "Selection canceled, exiting"
    exit 1
}

case $MIRROR_CHOICE in
    1) MIRROR_URL="https://docker.xuanyuan.me" ;; 
    2) MIRROR_URL="https://mirror.ccs.tencentyun.com" ;; 
    3) MIRROR_URL="https://docker.mirrors.ustc.edu.cn" ;; 
    4) MIRROR_URL="https://hub-mirror.c.163.com" ;; 
    5) MIRROR_URL="https://05f073ad3c0010ea0f4bc00b7105ec20.mirror.swr.myhuaweicloud.com" ;; 
    6) MIRROR_URL="https://registry.aliyuncs.com" ;; 
    7) MIRROR_URL=$(whiptail --title "Custom mirror" --inputbox "Enter the full mirror URL:" 10 60 3>&1 1>&2 2>&3) ;; 
    8) MIRROR_URL="" ;; 
esac

if [ -n "$MIRROR_URL" ]; then
    mkdir -p /etc/docker
    if [ -f /etc/docker/daemon.json ]; then
        cp /etc/docker/daemon.json /etc/docker/daemon.json.bak
    fi
    cat > /etc/docker/daemon.json <<EOF
{
    "dns": ["8.8.8.8", "114.114.114.114"],
    "registry-mirrors": ["$MIRROR_URL"]
}
EOF
    whiptail --title "Mirror added" --msgbox "Added mirror: $MIRROR_URL\nPress Enter to restart Docker and continue..." 12 70
    echo "------------------------------------------------------------"
    echo "Restarting Docker..."
    systemctl restart docker.service
fi

# Create the installation directories
echo "------------------------------------------------------------"
echo "Creating installation directories..."
# Create the data directory if it does not exist
if [ ! -d /opt/xiaozhi-server/data ]; then
    mkdir -p /opt/xiaozhi-server/data
    echo "Created data directory: /opt/xiaozhi-server/data"
else
    echo "Directory xiaozhi-server/data already exists, skipping"
fi

# Create the model directory if it does not exist
if [ ! -d /opt/xiaozhi-server/models/SenseVoiceSmall ]; then
    mkdir -p /opt/xiaozhi-server/models/SenseVoiceSmall
    echo "Created model directory: /opt/xiaozhi-server/models/SenseVoiceSmall"
else
    echo "Directory xiaozhi-server/models/SenseVoiceSmall already exists, skipping"
fi

echo "------------------------------------------------------------"
echo "Downloading the speech recognition model"
# Download the model file
MODEL_PATH="/opt/xiaozhi-server/models/SenseVoiceSmall/model.pt"
if [ ! -f "$MODEL_PATH" ]; then
    (
    for i in {1..20}; do
        echo $((i*5))
        sleep 0.5
    done
    ) | whiptail --title "Downloading" --gauge "Downloading the speech recognition model..." 10 60 0
    curl -fL --progress-bar https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt -o "$MODEL_PATH" || {
        whiptail --title "Error" --msgbox "Failed to download model.pt" 10 50
        exit 1
    }
else
    echo "model.pt already exists, skipping download"
fi

# Download only if no upgrade was done
if [ -z "$UPGRADE_COMPLETED" ]; then
    check_and_download "/opt/xiaozhi-server/docker-compose_all.yml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml"
    check_and_download "/opt/xiaozhi-server/data/.config.yaml" "https://ghfast.top/https://raw.githubusercontent.com/xinnan-tech/xiaozhi-esp32-server/refs/heads/main/main/xiaozhi-server/config_from_api.yaml"
fi

# Start the Docker services
(
echo "------------------------------------------------------------"
echo "Pulling Docker images..."
echo "This may take a few minutes"
docker compose -f /opt/xiaozhi-server/docker-compose_all.yml up -d

if [ $? -ne 0 ]; then
    whiptail --title "Error" --msgbox "The Docker services failed to start. Choose another mirror and run this script again" 10 60
    exit 1
fi

echo "------------------------------------------------------------"
echo "Checking whether the services have started..."
TIMEOUT=300
START_TIME=$(date +%s)
while true; do
    CURRENT_TIME=$(date +%s)
    if [ $((CURRENT_TIME - START_TIME)) -gt $TIMEOUT ]; then
        whiptail --title "Error" --msgbox "Startup timed out: the expected log message did not appear in time" 10 60
        exit 1
    fi
    
    if docker logs xiaozhi-esp32-server-web 2>&1 | grep -q "Started AdminApplication in"; then
        break
    fi
    sleep 1
done

    echo "The server has started. Finishing the setup..."
    echo "Starting services..."
    docker compose -f /opt/xiaozhi-server/docker-compose_all.yml up -d
    echo "Services started!"
)

# Secret key setup

# Get the server's public address
PUBLIC_IP=$(hostname -I | awk '{print $1}')
whiptail --title "Server secret" --msgbox "Open the console at one of these addresses in your browser and register an account: \n\nLocal address: http://127.0.0.1:8002/\nPublic address: http://$PUBLIC_IP:8002/ (on a cloud server, allow ports 8000, 8001, and 8002 in the security group).\n\nThe first registered user becomes the super administrator. Later users are regular users. Regular users can only bind devices and configure agents. The super administrator can also manage models, users, and parameters.\n\nPress Enter after you have registered" 20 76
SECRET_KEY=$(whiptail --title "Server secret" --inputbox "Log in to the console as the super administrator\nLocal address: http://127.0.0.1:8002/\nPublic address: http://$PUBLIC_IP:8002/\nIn the top menu, open More (参数字典) → Params Management (参数管理) and find the parameter code server.secret\nCopy its value and enter it below\n\nEnter the secret (leave empty to skip):" 18 76 3>&1 1>&2 2>&3)

if [ -n "$SECRET_KEY" ]; then
    python3 -c "
import sys, yaml; 
config_path = '/opt/xiaozhi-server/data/.config.yaml'; 
with open(config_path, 'r') as f: 
    config = yaml.safe_load(f) or {}; 
config['manager-api'] = {'url': 'http://xiaozhi-esp32-server-web:8002/xiaozhi', 'secret': '$SECRET_KEY'}; 
with open(config_path, 'w') as f: 
    yaml.dump(config, f); 
"
    docker restart xiaozhi-esp32-server
fi

# Show the addresses
LOCAL_IP=$(hostname -I | awk '{print $1}')

# The ws address cannot be read from the log file, so it is hardcoded
whiptail --title "Installation complete!" --msgbox "\
Server addresses:\n\
Console: http://$LOCAL_IP:8002\n\
OTA address: http://$LOCAL_IP:8002/xiaozhi/ota/\n\
Vision analysis endpoint: http://$LOCAL_IP:8003/mcp/vision/explain\n\
WebSocket address: ws://$LOCAL_IP:8000/xiaozhi/v1/\n\
\nInstallation finished. Thank you for using Xiaozhi!\nPress Enter to exit..." 16 70
