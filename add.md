
以下是基于 **Textual + Pymavlink** 重构后的 `mavtui` 开发与发布计划。

-----

## 1\. 技术栈与核心依赖

* **语言**: Python 3.10+ (利用新版类型提示和 Pattern Matching)
* **UI 框架**: [Textual](https://textual.textualize.io/) (核心)
* **MAVLink 库**: `pymavlink` (Python 事实标准，极其成熟)
* **打包/分发**:
  * 开发: `uv` (极速 Python 包管理器，Rust 编写，强烈推荐)
  * 构建: `PyInstaller` (生成单文件二进制)
  * 发布: GitHub Releases (二进制) -\> Homebrew Tap / Winget

-----

## 2\. 架构设计：响应式数据流

在 Textual 中，核心挑战是 **高频 MAVLink 数据流 (500Hz+)** 与 **UI 刷新率 (20-30Hz)** 的解耦。绝不能来一个包刷新一次 UI，否则终端会卡死。

### 核心架构图 (PlantUML)

```plantuml
@startuml
!theme plain
skinparam componentStyle rectangle

package "Backend (Async Worker)" {
    [MAVLink Connection] as MAV
    [Message Processor] as PROC
}

package "State Layer (Source of Truth)" {
    component "Data Store" as STORE {
        [Vehicle State (Dict)]
        [Message Stats (Counter)]
        [Connection Status]
    }
}

package "Frontend (Textual UI)" {
    [App (Main Loop)] as APP
    frame "Widgets" {
        [Msg List View] as LIST
        [Detail Inspector] as DETAIL
        [Semantic Panel (EKF)] as PANEL
    }
}

MAV -> PROC : Raw Bytes / Msg
PROC -> STORE : Update State (High Freq)
note right of PROC
  Parsing & Logic
  (No UI Code)
end note

APP ..> STORE : Poll / Watch (Low Freq ~20Hz)
LIST <.. APP : Reactive Update
DETAIL <.. APP : Reactive Update
PANEL <.. APP : Reactive Update

note right of APP
  Decoupled UI Refresh
  Scheduled Timer
end note

@enduml
```

### 关键设计点

1. **Backend Worker (`pymavlink`)**:

      * 作为一个 `textual.worker.Worker` 运行。
      * 职责：`mavutil.mavlink_connection` 接收数据，解析，不做任何 UI 操作。
      * 输出：更新纯 Python 数据结构（`State Store`）。

2. **State Store (中间层)**:

      * 这不仅是数据缓存，更是**语义转换层**。
      * 例如：收到 `ESTIMATOR_STATUS`，Store 不仅存 raw fields，还立刻计算 `ekf_healthy: bool` 或 `flags_decoded: list[str]`。UI 层直接拿处理好的数据。

3. **Frontend (Textual)**:

      * 使用 `App.set_interval(1/20, self.update_ui)` 定时从 Store 拉取数据。
      * 利用 Textual 的 `Reactive` 属性，只有数据真的变了才重绘。

-----

## 3\. 详细迭代路线图

### 阶段 0：搭建骨架与验证 (Day 1)

**目标**：跑通 Textual + Pymavlink，不卡顿。

* **任务**:
    1. 用 `uv init` 初始化项目。
    2. 创建一个 Textual App，左侧 `ListView`，右侧 `Static` (Log)。
    3. 启动一个后台 Worker 连接 `udp:127.0.0.1:14550`。
    4. 收到 `HEARTBEAT` 时，在 UI 上闪烁一个指示灯（Emoji）。

### 阶段 1：MVP - 基础 Inspector (Week 1)

**目标**：替代 QGC Inspector 的 80% 功能。

* **布局 (CSS Grid)**:
  * 使用 Textual 的 CSS `grid-template-columns: 1fr 2fr;` 实现左右分栏。
* **功能**:
  * **左栏 (Message List)**: 显示 Msg Name, Hz (计算频率), SysID。
  * **右栏 (JSON Dump)**: 选中消息后，使用 Textual 的 `Pretty` 或 `Tree` 组件展示字段。
  * **高亮**: 利用 `Rich` 库（Textual 的底层）高亮变化的数值。

### 阶段 2：语义化与专家模式 (Week 2-3)

**目标**：实现“状态 \> 数据”的原则。

* **实现 EKF 面板**:
  * 不需要看 `ESTIMATOR_STATUS.flags` 的整数值。
  * UI 显示：`Pos Horiz: OK (Green)`, `Mag: BAD (Red)`.
* **实现“红绿灯”组件**:
  * 利用 Textual 的 CSS class (`.status-ok`, `.status-warn`) 动态改变背景色。
* **键盘交互**:
  * 绑定按键 `e` -\> 弹出 EKF Modal。
  * 绑定按键 `space` -\> 暂停数据更新（Freeze）。

### 阶段 3：打包与发布 (Week 4)

**目标**：一行命令安装。

* **构建**: 使用 `PyInstaller` 将 Python 环境打包成单文件。
  * `pyinstaller --onefile --name mavtui app.py`
* **CI/CD**: GitHub Actions 自动构建 macOS/Linux/Windows 二进制。
* **Brew Tap**: 创建 `homebrew-mavtui` 仓库，指向 Release 的二进制。

-----

## 4\. Textual 开发特别指南

你需要在 Textual 中使用以下 MAVLink 特定技巧：

### 4.1 布局 (CSS 是灵魂)

不要在 Python 里写布局逻辑，全写在 `.tcss` 文件里。

```css
Screen {
    layout: grid;
    grid-size: 2; /* 2列 */
    grid-columns: 30% 70%;
}

#msg_list {
    dock: left;
    border-right: solid green;
}

.status_good {
    color: $text;
    background: $success;
}
```

### 4.2 数据节流 (Throttling)

千万不要用 `watch` 去监听每一个 MAVLink 包。
**正确做法**:

```python
class MavTuiApp(App):
    def on_mount(self):
        # 1. 启动后台接收线程
        self.run_worker(self.mavlink_loop, exclusive=True)
        # 2. UI 刷新定时器 (20Hz)
        self.set_interval(0.05, self.refresh_ui)

    def refresh_ui(self):
        # 从 Store 取数据更新 Widget
        # 这样无论 MAVLink 跑 500Hz 还是 1000Hz，UI 负载都是恒定的
        current_msg = self.store.get_selected_msg()
        self.query_one("#inspector").update(current_msg)
```

-----

## 5\. 你可以立刻开始的第一步

不需要庞大的计划，只需要验证 **Textual 能否优雅地显示 MAVLink 数据**。

**立刻执行的代码 (Proof of Concept):**

先安装依赖：

```bash
uv init mavtui
cd mavtui
uv add textual pymavlink
```

创建 `main.py`：

```python
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, Label
from textual.containers import Container
from textual.worker import Worker
from pymavlink import mavutil
import time

class MavDataStore:
    """简单的内存数据存储"""
    def __init__(self):
        self.heartbeat_count = 0
        self.last_msg_type = "WAITING..."
        self.connected = False

store = MavDataStore()

class MavTui(App):
    CSS = """
    #status-box {
        background: $primary-darken-2;
        border: solid green;
        height: 10;
        content-align: center middle;
    }
    .connected {
        border: solid $success;
        color: $success;
    }
    """

    BINDINGS = [("q", "quit", "Quit")]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Label("MAVLink Inspector MVP", id="title"),
            Static("Waiting for connection...", id="status-box"),
        )
        yield Footer()

    def on_mount(self) -> None:
        self.run_worker(self.mavlink_worker, thread=True)
        self.set_interval(0.1, self.update_ui)  # 10Hz UI刷新

    def update_ui(self) -> None:
        status_box = self.query_one("#status-box")
        status_box.update(f"Last Msg: {store.last_msg_type}\nHeartbeats: {store.heartbeat_count}")
        
        if store.connected:
            status_box.add_class("connected")

    def mavlink_worker(self) -> None:
        # 模拟连接，或者改为真实的 udp:127.0.0.1:14550
        connection = mavutil.mavlink_connection('udp:127.0.0.1:14550')
        
        while True:
            msg = connection.recv_match(blocking=True)
            if msg:
                store.connected = True
                store.last_msg_type = msg.get_type()
                if msg.get_type() == 'HEARTBEAT':
                    store.heartbeat_count += 1

if __name__ == "__main__":
    MavTui().run()
```

### 你的下一步行动

1. **运行上面的代码**。
2. 在另一个终端启动一个 MAVLink 发送源（例如 `sim_vehicle.py` 或者简单的 pymavlink 发送脚本）。
3. 看到界面上的数字在跳动，MVP 的地基就打好了。
