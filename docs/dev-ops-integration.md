# Automatic Upgrades for Full-Module Source Deployments

This tutorial is for enthusiasts who deploy all modules from source. It shows how to use scripts to automatically pull the source code, build it, and start the services, for the most efficient way to upgrade the system.

This project's test platform, `https://2662r3426b.vicp.fun`, has used this method since it opened, with good results.

You can also follow the video tutorial by Bilibili creator `毕乐labs`: [Step-by-step tutorial on automatic updates for the open source xiaozhi-server and configuring the latest MCP access point](https://www.bilibili.com/video/BV15H37zHE7Q)

# Prerequisites
- Your computer/server runs Linux
- You have already got the whole process working end to end
- You like to keep up with the latest features but find manual deployment a bit tedious, and want an automatic way to update

The second condition is required. Some of the files and environments in this tutorial, such as the JDK, Node.js, and Conda environments, only exist once you have completed the whole process. If you have not, you may not understand what I mean when I mention a particular file.

# What this tutorial achieves
- Solves the problem of not being able to pull the latest source code from within mainland China
- Automatically pulls the code and builds the frontend files
- Automatically pulls the code, builds the Java files, kills the process on port 8002, and starts port 8002 again
- Automatically pulls the Python code, kills the process on port 8000, and starts port 8000 again

# Step 1: Choose your project directory

For example, I chose the directory below, which is a new, empty directory. To avoid mistakes, you can use the same one:
```
/home/system/xiaozhi
```

# Step 2: Clone the project
First, pull the source code. This command works on servers and computers on networks in mainland China without a VPN. Elsewhere you can drop the `https://ghproxy.net/` prefix.

```
cd /home/system/xiaozhi
git clone https://ghproxy.net/https://github.com/xinnan-tech/xiaozhi-esp32-server.git
```

When it finishes, your project directory contains a new `xiaozhi-esp32-server` folder, which is the project's source code.

# Step 3: Copy the base files

If you have already completed the whole process, you will be familiar with the funasr model file `xiaozhi-server/models/SenseVoiceSmall/model.pt` and your private configuration file `xiaozhi-server/data/.config.yaml`.

Copy both files to the new directory like this:
```
# Create the required directory
mkdir -p /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/data/

cp <full path of your existing .config.yaml> /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/data/.config.yaml
cp <full path of your existing model.pt> /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/models/SenseVoiceSmall/model.pt
```

# Step 4: Create three automatic build scripts

## 4.1 Automatically build the manager-web module
In `/home/system/xiaozhi/`, create a file named `update_8001.sh` with the following content:

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git fetch --all
git reset --hard
git pull origin main


cd /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-web
npm install
npm run build
rm -rf /home/system/xiaozhi/manager-web
mv /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-web/dist /home/system/xiaozhi/manager-web
```

After saving it, make it executable:
```
chmod 777 update_8001.sh
```
Then continue below.

## 4.2 Automatically build and run the manager-api module
In `/home/system/xiaozhi/`, create a file named `update_8002.sh` with the following content:

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git pull origin main


cd /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-api
rm -rf target
mvn clean package -Dmaven.test.skip=true
cd /home/system/xiaozhi/

# Find the process ID using port 8002
PID=$(sudo netstat -tulnp | grep 8002 | awk '{print $7}' | cut -d'/' -f1)

rm -rf /home/system/xiaozhi/xiaozhi-esp32-api.jar
mv /home/system/xiaozhi/xiaozhi-esp32-server/main/manager-api/target/xiaozhi-esp32-api.jar /home/system/xiaozhi/xiaozhi-esp32-api.jar

# Check whether a process ID was found
if [ -z "$PID" ]; then
  echo "No process is using port 8002"
else
  echo "Found the process using port 8002, process ID: $PID"
  # Kill the process
  kill -9 $PID
  kill -9 $PID
  echo "Killed process $PID"
fi

nohup java -jar xiaozhi-esp32-api.jar --spring.profiles.active=dev &

tail -f nohup.out
```

After saving it, make it executable:
```
chmod 777 update_8002.sh
```
Then continue below.

## 4.3 Automatically run the Python project
In `/home/system/xiaozhi/`, create a file named `update_8000.sh` with the following content:

```
cd /home/system/xiaozhi/xiaozhi-esp32-server
git pull origin main

# Find the process ID using port 8000
PID=$(sudo netstat -tulnp | grep 8000 | awk '{print $7}' | cut -d'/' -f1)

# Check whether a process ID was found
if [ -z "$PID" ]; then
  echo "No process is using port 8000"
else
  echo "Found the process using port 8000, process ID: $PID"
  # Kill the process
  kill -9 $PID
  kill -9 $PID
  echo "Killed process $PID"
fi
cd main/xiaozhi-server
# Initialize the conda environment
source ~/.bashrc
conda activate xiaozhi-esp32-server
pip install -r requirements.txt
nohup python app.py >/dev/null &
tail -f /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/tmp/server.log
```

After saving it, make it executable:
```
chmod 777 update_8000.sh
```
Then continue below.

# Routine updates

Once these scripts are in place, run the following commands in order for routine updates. They update and start everything automatically.

```
cd /home/system/xiaozhi
# Update the web program
./update_8001.sh
# Update and start the Java program
./update_8002.sh
# Update and start the Python program
./update_8000.sh


# To view the Java logs later, run
tail -f nohup.out
# To view the Python logs later, run
tail -f /home/system/xiaozhi/xiaozhi-esp32-server/main/xiaozhi-server/tmp/server.log
```

# Notes
The test platform `https://2662r3426b.vicp.fun` uses nginx as a reverse proxy. For the detailed nginx.conf, [see here](https://github.com/xinnan-tech/xiaozhi-esp32-server/issues/791).

## FAQ

### 1. Why don't I see port 8001?
Answer: 8001 is the port used to run the frontend in the development environment. For server deployments, we do not recommend running the frontend on port 8001 with `npm run serve`. Instead, build it into HTML files as in this tutorial and serve them with nginx.

### 2. Do I need to run SQL statements manually for each update?
Answer: No. The project uses **Liquibase** to manage database versions, and it runs new SQL scripts automatically.
