#!/bin/bash

# 配置项目参数
PROJECT_DIR="$HOME/ecoprop_py/python_ecoprop_pro"
GIT_REPO="https://github.com/18786262315/python_ecoprop_pro.git"
GIT_BRANCH="main"
LOG_DIR="$PROJECT_DIR/logs"
LOG_FILE="$LOG_DIR/log.txt"
PORT=7777
PYTHON_VENV="venv"
PYTHON_PACKAGE="python3.12-venv"
LIBREOFFICE_PACKAGE="libreoffice-writer"

# 确保日志目录存在
mkdir -p "$LOG_DIR"

echo "===== 开始部署: $(date) ====="

# 检查项目目录是否存在
if [ ! -d "$PROJECT_DIR" ]; then
    echo "项目目录不存在，从Git克隆仓库..."
    git clone "$GIT_REPO" "$PROJECT_DIR"
    if [ $? -ne 0 ]; then
        echo "克隆仓库失败，请检查仓库地址和网络连接"
        exit 1
    fi
    cd "$PROJECT_DIR" || exit 1
else
    # 进入项目目录
    cd "$PROJECT_DIR" || exit 1
    
    # 检查是否为Git仓库
    if [ ! -d ".git" ]; then
        echo "检测到目录不是Git仓库，将删除并重新克隆..."
        cd .. || exit 1
        rm -rf "$PROJECT_DIR"
        git clone "$GIT_REPO" "$PROJECT_DIR"
        if [ $? -ne 0 ]; then
            echo "重新克隆仓库失败"
            exit 1
        fi
        cd "$PROJECT_DIR" || exit 1
    else
        echo "强制同步最新代码..."
        BACKUP_DIR="$LOG_DIR/deploy_backups"
        mkdir -p "$BACKUP_DIR"
        TIMESTAMP=$(date +%Y%m%d-%H%M%S)

        # 强制重置会覆盖本地修改，重置前保留一份补丁用于恢复。
        if ! git diff --quiet HEAD --; then
            BACKUP_FILE="$BACKUP_DIR/local-$TIMESTAMP.patch"
            git diff HEAD -- > "$BACKUP_FILE"
            echo "本地修改已备份到: $BACKUP_FILE"
        fi

        if ! git fetch origin "$GIT_BRANCH"; then
            echo "拉取远程代码失败，停止部署"
            exit 1
        fi

        if ! git reset --hard "origin/$GIT_BRANCH"; then
            echo "强制更新代码失败，停止部署"
            exit 1
        fi

        echo "当前代码版本: $(git log -1 --oneline)"
    fi
fi

# 检查requirements.txt是否存在
if [ ! -f "requirements.txt" ]; then
    echo "错误：项目目录中未找到 requirements.txt 文件"
    echo "请确认仓库中包含该文件，或手动创建后重新运行脚本"
    exit 1
fi

# 检查并安装Python虚拟环境依赖
echo "检查Python虚拟环境依赖..."
if ! dpkg -s "$PYTHON_PACKAGE" >/dev/null 2>&1; then
    echo "未找到$PYTHON_PACKAGE，开始安装..."
    sudo apt update -y
    sudo apt install -y "$PYTHON_PACKAGE"
    if [ $? -ne 0 ]; then
        echo "$PYTHON_PACKAGE安装失败，请手动检查"
        exit 1
    fi
else
    echo "$PYTHON_PACKAGE已安装，跳过安装步骤"
fi

# Word 转 PDF 依赖 LibreOffice 无界面转换
if ! command -v soffice >/dev/null 2>&1 && ! command -v libreoffice >/dev/null 2>&1; then
    echo "未找到 LibreOffice，开始安装..."
    sudo apt update -y
    sudo apt install -y "$LIBREOFFICE_PACKAGE"
    if ! command -v soffice >/dev/null 2>&1 && ! command -v libreoffice >/dev/null 2>&1; then
        echo "LibreOffice 安装失败，请手动检查"
        exit 1
    fi
else
    echo "LibreOffice 已安装，跳过安装步骤"
fi

# 检查虚拟环境是否存在，不存在则创建
if [ ! -d "$PYTHON_VENV" ]; then
    echo "创建虚拟环境..."
    python3 -m venv "$PYTHON_VENV"
else
    echo "虚拟环境已存在，跳过创建步骤"
fi

# 激活虚拟环境并安装依赖
echo "激活虚拟环境并安装依赖..."
source "$PYTHON_VENV/bin/activate"
pip3 install --upgrade pip
pip3 install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "依赖安装失败，请检查requirements.txt内容"
    exit 1
fi

# 停止可能正在运行的进程
echo "停止现有进程..."
PID=$(ps aux | grep "uvicorn manger:app" | grep -v grep | awk '{print $2}')
if [ -n "$PID" ]; then
    kill -9 "$PID"
    sleep 2
fi

# 启动应用
echo "启动应用程序..."
nohup uvicorn manger:app --host 0.0.0.0 --port "$PORT" > "$LOG_FILE" 2>&1 &

# 检查是否启动成功
sleep 3
if pgrep -f "uvicorn manger:app" > /dev/null; then
    echo "应用启动成功，端口: $PORT"
    echo "日志文件: $LOG_FILE"
else
    echo "应用启动失败，请查看日志: $LOG_FILE"
    exit 1
fi

echo "===== 部署完成: $(date) ====="
