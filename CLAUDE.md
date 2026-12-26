# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

WebATM is a modern **standalone** web client for the Vatm-Engine Air Traffic Management (ATM) simulator. It provides a web interface using MapLibre GL for aircraft visualization and radar display, connecting to Vatm-Engine simulation servers via network protocols. The project features Docker containerization, TypeScript-based frontend, and connection to a Vatm-Engine server.

## Requirements

- **Python**: 3.13 or higher
- **Node.js**: 22+ with npm (for TypeScript development)
- **Docker**: 20.10+ with Docker Compose 2.0+ (for containerized deployment)
- **Vatm-Engine**: Version 1.1.0 or higher (automatically managed by WebATM)

## Running and Testing Commands

### Starting the Application
```bash
# Run the main web server
python WebATM.py
```

The web interface will be available at http://localhost:8082

### Frontend (TypeScript) Development
The TypeScript source lives in the top-level `frontend/` directory. Build output is emitted to `WebATM/static/dist/` (consumed by the Flask templates) and vendored third-party assets (FontAwesome, MapLibre GL CSS) are copied into `WebATM/static/vendor/` by the `vendor-assets` prebuild step.

```bash
# Navigate to frontend directory
cd frontend/

# Install dependencies
npm install

# Production build (also runs vendor-assets prebuild)
npm run build              # alias for build:production
npm run build:production   # NODE_ENV=production webpack
npm run build:dev          # development build

# Watch for changes during development
npm run watch

# Type checking only
npm run type-check

# Copy vendored assets only
npm run vendor-assets
```

A convenience script `script/build_frontend.sh` runs the full production build from the repo root.

### Docker Deployment

#### Using Docker Compose (Recommended)
```bash
# Start the application stack
docker-compose up -d

# View logs
docker-compose logs -f webatm

# Stop the stack
docker-compose down
```

#### Building Docker Image Manually
```bash
# Build the Docker image
docker build -t webatm:latest .

# Run the container
docker run -p 8082:8082 webatm:latest
```

#### Docker Environment Variables
- `FLASK_ENV` - Set to 'production' for production deployment
- `BLUESKY_SERVER_HOST` - Vatm-Engine server hostname/IP address (default: localhost)
- `WEB_PORT` - Web server port (default: 8082)
- `WEB_HOST` - Web server bind address. **Default is `0.0.0.0`** (`WebATM/main.py`), i.e. every interface — the UI is reachable from the whole network, not just this machine. Set `WEB_HOST=localhost` to restrict it. Do not assume the server is only locally reachable.
- `HEARTBEAT_INTERVAL` - Heartbeat interval in seconds (default: 30)

#### Vatm-Engine Server Configuration
This web client connects to Vatm-Engine servers using the default Vatm-Engine network ports:
- **Port 11000** - For sending commands and events to the Vatm-Engine server
- **Port 11001** - For receiving simulation data and information from the server

## Architecture Overview

### Project Structure

```
WebATM/
├── WebATM.py                    # Main entry point
├── README.md                    # User-facing project documentation
├── CLAUDE.md                    # AI assistant guidance (this file)
├── WebATM/                      # Core web application package
│   ├── __init__.py             # Module initialization
│   ├── main.py                 # Server startup and Vatm-Engine auto-start
│   ├── app.py                  # Flask web application and routes
│   ├── bluesky_client.py       # Vatm-Engine standalone network client
│   ├── logger.py               # Logging configuration
│   ├── utils.py                # Utility functions
│   ├── proxy/                  # Modular proxy package for client-server communication
│   │   ├── __init__.py        # Package exports and global management
│   │   ├── core.py            # BlueSkyProxy main class (delegation layer)
│   │   ├── subscribers.py     # Subscriber registration
│   │   ├── handlers/          # Data event handlers by functionality
│   │   │   ├── __init__.py
│   │   │   ├── simulation.py  # SIMINFO, ACDATA handlers
│   │   │   ├── shapes.py      # POLY, POLYLINE handlers
│   │   │   ├── commands.py    # STACK, STACKCMDS handlers
│   │   │   ├── echo.py        # ECHO handler
│   │   │   ├── routes.py      # ROUTEDATA handler
│   │   │   ├── events.py      # RESET, REQUEST handlers
│   │   │   ├── visualization.py # PLOT, TRAILS, SHOWDIALOG handlers
│   │   │   └── navigation.py  # DEFWPT handler
│   │   └── managers/          # Focused manager modules
│   │       ├── __init__.py
│   │       ├── connection_manager.py  # Connection lifecycle management
│   │       ├── node_manager.py        # Node/server tracking
│   │       ├── command_processor.py   # Command processing
│   │       └── data_manager.py        # Data emission & state management
│   ├── server/                 # Server management modules
│   │   ├── __init__.py
│   │   ├── routes.py          # Flask route handlers
│   │   ├── bluesky_server_status.py  # Vatm-Engine server status management
│   │   ├── session_manager.py  # Session management
│   │   └── socket_handlers.py  # Socket.IO event handlers
│   ├── static/                 # Static web assets (served by Flask)
│   │   ├── css/               # Stylesheets (style.css)
│   │   ├── dist/              # Webpack build output (bundles + manifest.json)
│   │   ├── map/               # Offline MapLibre style JSON (light/dark)
│   │   ├── models/            # 3D aircraft .glb models (A320/A350/A380/EVTOL)
│   │   ├── tiles/             # Map tile assets
│   │   ├── vendor/            # Vendored third-party assets (fontawesome, maplibre-gl)
│   │   └── favicon.png        # Application favicon
│   └── templates/              # HTML templates
│       └── index.html         # Main web interface
├── frontend/                   # TypeScript frontend (separate from Python package)
│   ├── src/                   # TypeScript source code
│   │   ├── main.ts            # Application entry point
│   │   ├── core/              # Core application logic
│   │   │   ├── App.ts
│   │   │   ├── ConnectionStatusService.ts
│   │   │   ├── SocketManager.ts
│   │   │   └── StateManager.ts
│   │   ├── data/              # Data processing, types, and command metadata
│   │   │   ├── CommandHandler.ts
│   │   │   ├── CommandSignature.ts
│   │   │   ├── DataProcessor.ts
│   │   │   ├── aircraftCategories.ts
│   │   │   ├── aircraftDimensions.ts
│   │   │   ├── aircraftTypes.ts
│   │   │   └── types.ts
│   │   ├── ui/                # User interface components
│   │   │   ├── BlueSkyFileManager.ts
│   │   │   ├── CommandListView.ts
│   │   │   ├── CommandPaletteModal.ts
│   │   │   ├── ConnectionManager.ts
│   │   │   ├── Console.ts
│   │   │   ├── ConsoleManager.ts
│   │   │   ├── ConsoleMapPicker.ts
│   │   │   ├── Controls.ts
│   │   │   ├── EchoManager.ts
│   │   │   ├── Header.ts
│   │   │   ├── ModalManager.ts
│   │   │   ├── Modals.ts
│   │   │   ├── ServerManager.ts
│   │   │   ├── SettingsModal.ts
│   │   │   ├── map/           # Map-related components
│   │   │   │   ├── EntityRenderer.ts
│   │   │   │   ├── MapDisplay.ts
│   │   │   │   ├── MapOverlay.ts
│   │   │   │   ├── aircraft/  # 2D and 3D aircraft renderers
│   │   │   │   │   ├── Aircraft2DRenderer.ts
│   │   │   │   │   ├── Aircraft3DRenderer.ts
│   │   │   │   │   ├── AircraftCreationManager.ts
│   │   │   │   │   ├── AircraftInteractionManager.ts
│   │   │   │   │   ├── AircraftRenderer.ts
│   │   │   │   │   ├── AircraftRendererFactory.ts
│   │   │   │   │   ├── AircraftRoute3DRenderer.ts
│   │   │   │   │   ├── AircraftRouteRenderer.ts
│   │   │   │   │   ├── AircraftRoutes.ts
│   │   │   │   │   └── AircraftShapes.ts
│   │   │   │   ├── rendering/ # Shared 3D rendering primitives
│   │   │   │   │   ├── CustomLayer3D.ts
│   │   │   │   │   └── IEntityRenderer.ts
│   │   │   │   ├── routes/    # Route drawing UI
│   │   │   │   │   ├── RouteConstraintsModal.ts
│   │   │   │   │   ├── RouteDrawingManager.ts
│   │   │   │   │   └── RouteDrawingPreview.ts
│   │   │   │   └── shapes/    # 2D and 3D shape rendering
│   │   │   │       ├── Shape3DRenderer.ts
│   │   │   │       ├── ShapeDrawingManager.ts
│   │   │   │       └── ShapeRenderer.ts
│   │   │   └── panels/        # UI panels
│   │   │       ├── BasePanel.ts
│   │   │       ├── PanelResizer.ts
│   │   │       ├── left/
│   │   │       │   ├── DisplayOptionsPanel.ts
│   │   │       │   ├── MapControlsPanel.ts
│   │   │       │   └── SimulationNodesPanel.ts
│   │   │       └── right/
│   │   │           ├── AircraftInfoPanel.ts
│   │   │           ├── ConflictsPanel.ts
│   │   │           └── TrafficListPanel.ts
│   │   └── utils/             # Utility functions
│   │       ├── Logger.ts
│   │       └── StorageManager.ts
│   ├── scripts/
│   │   └── vendor-assets.js   # Copies vendor assets into WebATM/static/vendor/
│   ├── dist/                  # Local webpack output (mirrored to WebATM/static/dist/)
│   ├── package.json           # TypeScript dependencies
│   ├── tsconfig.json          # TypeScript configuration
│   └── webpack.config.js      # Webpack build configuration
├── script/                     # Build and utility scripts
│   ├── build_docker.sh        # Docker build script
│   ├── build_frontend.sh      # Frontend (TypeScript) build script
│   ├── run_webatm.sh          # Application startup script
│   └── wsgi.py                # WSGI configuration
├── requirements.txt            # Python dependencies (core)
├── requirements-dev.txt        # Development dependencies
├── requirements-prod.txt       # Production dependencies
├── pyproject.toml             # Python project configuration (Python 3.13+)
├── docker-compose.yml         # Docker Compose configuration
├── Dockerfile                 # Docker image definition
└── LICENSE                    # AGPL-3.0 license
```

## Architecture Overview

### Core Components

**Entry Point:**
- `WebATM.py` - Main application entry point that initializes the web server

**Backend Architecture:**
- **Flask Application** (`WebATM/app.py`) - Web server with factory pattern, session management, and Socket.IO integration
- **Vatm-Engine Client** (`WebATM/bluesky_client.py`) - Direct network communication with Vatm-Engine servers
- **Proxy Package** (`WebATM/proxy/`) - Modular proxy system using composition pattern:
  - `core.py` - Main BlueSkyProxy delegation layer
  - `managers/` - Specialized modules (connection, node, command, data management)
  - `handlers/` - Event handlers organized by functionality (simulation, shapes, commands, etc.)
  - `subscribers.py` - Handler registration system
- **Server Package** (`WebATM/server/`) - Flask routes, session management, and Socket.IO handlers

**Frontend Architecture (top-level `frontend/` package):**
- **TypeScript Core** (`frontend/src/core/`) - Application controller, socket management, state management
- **User Interface** (`frontend/src/ui/`) - Modular components for map, panels, controls, modals, command palette, and Vatm-Engine file management
- **Data Layer** (`frontend/src/data/`) - Command handling/signatures, data processing, type definitions, and aircraft category/type/dimension catalogs
- **MapLibre GL + Three.js Integration** - Interactive 2D map plus 3D aircraft, route, and shape rendering via custom MapLibre layers
- **Build Output** - Webpack emits hashed bundles to `WebATM/static/dist/` (with `manifest.json`); `frontend/scripts/vendor-assets.js` mirrors third-party assets into `WebATM/static/vendor/`

### Network Integration

**Vatm-Engine Communication:**
- Auto-starts the Vatm-Engine headless server with logging to `/tmp/bluesky_combined.log`
- Real-time data subscription via Socket.IO
- Multi-node simulation environment support

**Port Configuration:**
- **11000** - Command port (sending simulation commands)
- **11001** - Data port (receiving real-time simulation data)
- **8082** - Web server port (user interface)

**Data Flow:**
1. WebATM starts → Auto-launches the Vatm-Engine headless server
2. BlueSkyProxy connects → Manages network client connection
3. Real-time data → Socket.IO → TypeScript client → MapLibre GL (2D) / Three.js custom layers (3D)
4. User commands → WebSocket → Vatm-Engine server

## Development Guide

### Dependencies and Setup

**Python (3.13+):**
- Flask/Flask-SocketIO (web server)
- msgpack/pyzmq (Vatm-Engine protocol)
- NumPy (data processing)
- gunicorn (production serving)

**TypeScript:**
- MapLibre GL (2D map visualization)
- Three.js (3D aircraft, routes, shapes)
- Socket.IO client (real-time communication)
- @turf/circle (geospatial operations)
- pmtiles (offline tile bundles)
- FontAwesome (icons, vendored at build time)
- Webpack (bundling)

**Installation:** See `requirements.txt` (core), `requirements-dev.txt` (development), `requirements-prod.txt` (production), and `pyproject.toml` (full configuration)

### Development Workflow

**Code Quality Tools:**
```bash
# Python (configured in pyproject.toml)
ruff check .                    # Check code quality
ruff format .                   # Auto-format code
mypy WebATM/                    # Type checking (if installed)

# TypeScript
cd frontend/
npm run type-check              # Type checking only
```

**Backend Development:**
1. Edit Python files in `WebATM/`
2. Run `python WebATM.py` for testing
3. Use `ruff check .` and `ruff format .` before committing

**Frontend Development:**
1. Edit TypeScript files in `frontend/src/`
2. Build: `cd frontend && npm run build` or watch: `npm run watch`
3. Run `npm run type-check` for validation
4. Built bundles are emitted to `WebATM/static/dist/` and referenced from `WebATM/templates/index.html` via the webpack manifest

### Extension Guidelines

**Backend Extensions:**
- **Routes:** Add to `WebATM/server/routes.py`
- **Proxy Handlers:** Add to `WebATM/proxy/handlers/` by functionality
- **Proxy Managers:** Extend `WebATM/proxy/managers/` for new capabilities
- **Network Features:** Extend `bluesky_client.py`

**Frontend Extensions:**
- **UI Components:** Follow pattern in `ui/` directory
- **Map Features:** Add to `ui/map/` components
- **Data Processing:** Extend `data/types.ts` and `DataProcessor.ts`

**Best Practices:**
- Follow modular composition pattern (proxy package)
- Keep modules under 500 lines
- Use clear separation of concerns
- Register new handlers in `proxy/subscribers.py`

## Production Deployment

### Docker Deployment

**Quick Start:**
```bash
docker-compose up -d            # Start application stack
docker-compose logs -f webatm   # View logs
docker-compose down             # Stop stack
```

**Manual Docker:**
```bash
docker build -t webatm:latest .
docker run -p 8082:8082 webatm:latest
```

### Configuration

**Environment Variables:**
- `FLASK_ENV=production` - Production mode
- `WEB_HOST=0.0.0.0` - Bind address; this is already the default, so container networking needs no override. Pass `localhost` to restrict the server to the machine it runs on.
- `WEB_PORT=8082` - Web server port
- `BLUESKY_SERVER_HOST=localhost` - Vatm-Engine server location
- `HEARTBEAT_INTERVAL=30` - Connection heartbeat interval

**Deployment Checklist:**
1. Configure environment variables in `docker-compose.yml`
2. Set production environment variables
3. Deploy with `docker-compose up -d`
4. Monitor with `docker-compose ps` and logs

### Security Features
- Capability dropping and no-new-privileges in Docker
- Session management with configurable timeouts
- Heartbeat-based connection monitoring
- Environment-based configuration

## Important Notes

**Project Characteristics:**
- **Standalone web client** (not an integrated Vatm-Engine plugin)
- **Python 3.13+** and **Vatm-Engine 1.1.0+** required
- **TypeScript-first** frontend architecture
- **Auto-start** the Vatm-Engine server in headless mode
- **Docker-ready** for production deployment

**Development Reminders:**
- Use `pyproject.toml` for Python configuration
- Follow modular composition pattern in proxy package
- Run linting tools before committing
- `WEB_HOST` already defaults to `0.0.0.0`, so production needs no override — but that also means the UI answers on every interface by default. Harden by setting `WEB_HOST=localhost` plus a reverse proxy, not by assuming the default is safe.
- Vatm-Engine ports (11000/11001) are not configurable

## Authoring simulation scenarios

If the task involves creating or modifying a simulation scenario (`.scn` file) — traffic scenarios, airport capacity tests, departure/arrival sequencing — **read `FTS Server/scenario/HUONG_DAN_TAO_KICH_BAN.md` first.**

That guide is the single source of truth for scenario work. It covers the mandatory 7-step process (survey sources → rules config → generator → calibration → independent verification → headless run → report) and, more importantly, **every engine pitfall the project has paid for**: the `IC` double-prefix hang, aircraft deleted at the last waypoint, `MOVE` cadence and the free-flight gap, `VNAV` stalling after `DELRTE`, SID chains starting outside the runway, and four measurement traps that make correct scenarios look broken.

Non-negotiable rules for this work:

- **Never invent data.** Missing coordinate, altitude, speed, or regulation → stop and ask. If a value must be inferred, flag it `can_xac_nhan: true` with the reason in the rules JSON.
- **Verify by running the simulation**, not by checking the schedule. A schedule that passes every static check can still have two aircraft taxi 3 m through each other — that happened.
- The verification script must be **independent** of the generator: it reads the rules file and recomputes from scratch. Reusing the generator's own functions only proves self-consistency.
- Fixed seed; same source and parameters must reproduce identical output on any machine.
- Back up before overwriting an existing `.scn`.

Confirm the environment first with `python "FTS Server/scenario/kiem_tra_moi_truong.py"` (11 checks, including an actual headless simulation run).

Reference implementation covering all seven steps: the VVDN alternating-departure scenario — `vvdn_xenke_rules.json`, `_gen_vvdn_xenke_60min.py`, `_calib_vvdn_xenke.py`, `_verify_vvdn_xenke.py` (30 verification checks; since 2026-11-04 a single 60-minute alternating phase at the minimum separations of the Da Nang parallel-runway draft procedure, the Da Nang MANOP draft (without its advisory 8 NM landing spacing, per the user) and ICAO Doc 4444 — **not** `compliance_rulesets/VVDN.json`, which misreads the draft's departure-vs-arrival table as an arrival-arrival matrix).

**Naming note:** the underlying simulation engine is referred to as **Vatm-Engine** throughout user-facing text and documentation. Internal code (the vendored `FTS Server/bluesky/` package, its imports, the `bluesky_client.py`/`BlueSkyProxy` identifiers, the `BLUESKY_SERVER_HOST` env var, and `/api/bluesky/*` routes) intentionally keeps its original "bluesky" naming — only prose/UI was rebranded, not the internal implementation.
