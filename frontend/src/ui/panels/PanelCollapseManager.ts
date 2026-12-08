/**
 * Panel Collapse Manager
 *
 * Lets the three docked areas of the live simulation layout be collapsed and
 * re-opened independently, so the radar map can take over the freed space:
 *   - left   : .left-panel        (Scenario Launcher, Recorder, Replay, Nodes, Map, Display...)
 *   - right  : .right-panel       (Traffic, Aircraft Info, Conflicts)
 *   - bottom : .console-container (Command Console, Echo Messages)
 *
 * UI it adds (all injected at runtime, so the Flask template stays untouched):
 *   - small arrow tabs attached to the map edge next to each panel
 *     (‹ › for the sidebars, ⌄ ⌃ for the bottom bar) -- they stay visible while
 *     the panel is collapsed, so it can always be reopened;
 *   - quick toggles in the header (left / bottom / right / fullscreen map);
 *   - Ctrl+Shift+F to hide or show all three panels at once.
 *
 * State is persisted in localStorage (key "webatm-panel-collapse").
 *
 * Collapsing is a CSS transition on flex-basis (see style.css, "Collapsible
 * panels"). MapLibre is told about the new canvas size from a ResizeObserver on
 * the #map element (throttled to one resize per frame) and once more when the
 * transition ends, so the map never shows grey/blank strips and pointer
 * coordinates (unproject) stay aligned with the cursor.
 */

import { storage } from '../../utils/StorageManager';
import { logger } from '../../utils/Logger';

export type CollapsiblePanel = 'left' | 'right' | 'bottom';

interface CollapseState {
    left: boolean;   // true = collapsed
    right: boolean;
    bottom: boolean;
}

interface ResizableMap {
    resize(): void;
}

const PANELS: CollapsiblePanel[] = ['left', 'right', 'bottom'];

const PANEL_SELECTOR: Record<CollapsiblePanel, string> = {
    left: '.left-panel',
    right: '.right-panel',
    bottom: '.console-container',
};

const PANEL_LABEL: Record<CollapsiblePanel, string> = {
    left: 'left sidebar',
    right: 'right sidebar',
    bottom: 'console bar',
};

/** Arrow shown on the edge tab: [when open (click collapses), when collapsed (click expands)] */
const TAB_ARROW: Record<CollapsiblePanel, [string, string]> = {
    left: ['‹', '›'],
    right: ['›', '‹'],
    bottom: ['⌄', '⌃'],
};

/** Tiny layout glyphs for the header quick toggles (filled strip = the panel). */
const HEADER_ICON: Record<CollapsiblePanel, string> = {
    left: '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="11" rx="1.5" fill="none" stroke="currentColor"/><rect x="2" y="3" width="4" height="10" fill="currentColor"/></svg>',
    right: '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="11" rx="1.5" fill="none" stroke="currentColor"/><rect x="10" y="3" width="4" height="10" fill="currentColor"/></svg>',
    bottom: '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="11" rx="1.5" fill="none" stroke="currentColor"/><rect x="2" y="9.5" width="12" height="3.5" fill="currentColor"/></svg>',
};

export class PanelCollapseManager {
    private static readonly STORAGE_KEY = 'panel-collapse';
    private static readonly CONTAINER_CLASS: Record<CollapsiblePanel, string> = {
        left: 'left-collapsed',
        right: 'right-collapsed',
        bottom: 'bottom-collapsed',
    };

    private state: CollapseState = { left: false, right: false, bottom: false };
    private container: HTMLElement | null = null;
    private tabs: Partial<Record<CollapsiblePanel, HTMLButtonElement>> = {};
    private headerButtons: Partial<Record<CollapsiblePanel, HTMLButtonElement>> = {};
    private fullscreenButton: HTMLButtonElement | null = null;
    private resizeObserver: ResizeObserver | null = null;
    private resizeFrame: number | null = null;
    private settleTimer: number | null = null;
    private initialized = false;

    constructor(private readonly getMap: () => ResizableMap | null | undefined) {}

    public initialize(): void {
        if (this.initialized) return;

        this.container = document.querySelector('.main-container');
        if (!this.container) {
            logger.warn('PanelCollapseManager', '✗ .main-container not found, collapsible panels disabled');
            return;
        }
        this.initialized = true;

        this.state = this.loadState();

        // Apply the saved state without animating it in on page load.
        this.container.classList.add('panels-no-anim');
        this.injectEdgeTabs();
        this.injectHeaderButtons();
        this.applyState();
        // Force a style/layout flush so the collapsed sizes are committed,
        // then re-enable transitions for user-triggered toggles.
        void this.container.offsetHeight;
        this.container.classList.remove('panels-no-anim');

        this.setupMapResizeTracking();
        this.setupShortcut();

        logger.debug('PanelCollapseManager', 'Collapsible panels initialized', this.state);
    }

    // ------------------------------------------------------------------
    // Public API
    // ------------------------------------------------------------------

    public isCollapsed(panel: CollapsiblePanel): boolean {
        return this.state[panel];
    }

    public setCollapsed(panel: CollapsiblePanel, collapsed: boolean): void {
        if (this.state[panel] === collapsed) return;
        this.state[panel] = collapsed;
        this.applyState();
        this.saveState();
    }

    public toggle(panel: CollapsiblePanel): void {
        this.setCollapsed(panel, !this.state[panel]);
    }

    /** True when every panel is collapsed (the "fullscreen map" layout). */
    public isMapFullscreen(): boolean {
        return PANELS.every(p => this.state[p]);
    }

    /** Hide all three panels, or show all three if they are already hidden. */
    public toggleAll(): void {
        const collapse = !this.isMapFullscreen();
        PANELS.forEach(p => { this.state[p] = collapse; });
        this.applyState();
        this.saveState();
        logger.info('PanelCollapseManager', `Fullscreen map ${collapse ? 'on' : 'off'}`);
    }

    public expandAll(): void {
        PANELS.forEach(p => { this.state[p] = false; });
        this.applyState();
        this.saveState();
    }

    // ------------------------------------------------------------------
    // DOM
    // ------------------------------------------------------------------

    private injectEdgeTabs(): void {
        const mapContainer = document.querySelector('.map-container');
        if (!mapContainer) {
            logger.warn('PanelCollapseManager', '✗ .map-container not found, edge tabs not added');
            return;
        }

        PANELS.forEach(panel => {
            const tab = document.createElement('button');
            tab.type = 'button';
            tab.className = `panel-edge-tab panel-edge-tab--${panel}`;
            tab.dataset.panel = panel;
            const panelEl = document.querySelector(PANEL_SELECTOR[panel]);
            if (panelEl) {
                if (!panelEl.id) panelEl.id = `collapsible-${panel}-panel`;
                tab.setAttribute('aria-controls', panelEl.id);
            }
            tab.addEventListener('click', (e) => {
                e.stopPropagation();
                this.toggle(panel);
            });
            // Keep clicks/drags on the tab from reaching the map.
            tab.addEventListener('mousedown', e => e.stopPropagation());
            tab.addEventListener('dblclick', e => e.stopPropagation());
            mapContainer.appendChild(tab);
            this.tabs[panel] = tab;
        });
    }

    private injectHeaderButtons(): void {
        const headerRight = document.querySelector('.header .header-right');
        if (!headerRight) {
            logger.warn('PanelCollapseManager', '✗ .header-right not found, header toggles not added');
            return;
        }

        const group = document.createElement('div');
        group.className = 'panel-toggle-group';
        group.setAttribute('role', 'group');
        group.setAttribute('aria-label', 'Panel layout');

        // Order mirrors the screen: left, bottom, right.
        (['left', 'bottom', 'right'] as CollapsiblePanel[]).forEach(panel => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'control-btn panel-toggle-btn panel-toggle-btn--panel';
            btn.innerHTML = HEADER_ICON[panel];
            btn.addEventListener('click', () => this.toggle(panel));
            group.appendChild(btn);
            this.headerButtons[panel] = btn;
        });

        const fs = document.createElement('button');
        fs.type = 'button';
        fs.id = 'panels-fullscreen-btn';
        fs.className = 'control-btn panel-toggle-btn';
        fs.addEventListener('click', () => this.toggleAll());
        group.appendChild(fs);
        this.fullscreenButton = fs;

        const separator = document.createElement('div');
        separator.className = 'header-separator panel-toggle-sep';
        separator.textContent = '|';

        // Place the group just before the layout/settings buttons.
        const anchor = document.getElementById('reset-layout-btn');
        if (anchor && anchor.parentElement === headerRight) {
            headerRight.insertBefore(group, anchor);
            headerRight.insertBefore(separator, anchor);
        } else {
            headerRight.appendChild(separator);
            headerRight.appendChild(group);
        }
    }

    private applyState(): void {
        if (!this.container) return;

        PANELS.forEach(panel => {
            const collapsed = this.state[panel];
            this.container!.classList.toggle(PanelCollapseManager.CONTAINER_CLASS[panel], collapsed);

            const panelEl = document.querySelector(PANEL_SELECTOR[panel]);
            if (panelEl) {
                panelEl.setAttribute('aria-hidden', String(collapsed));
                // `inert` keeps keyboard focus out of a hidden panel.
                (panelEl as HTMLElement).inert = collapsed;
            }

            const action = collapsed ? 'Show' : 'Hide';
            const tab = this.tabs[panel];
            if (tab) {
                tab.textContent = TAB_ARROW[panel][collapsed ? 1 : 0];
                tab.title = `${action} ${PANEL_LABEL[panel]}`;
                tab.setAttribute('aria-label', `${action} ${PANEL_LABEL[panel]}`);
                tab.setAttribute('aria-expanded', String(!collapsed));
                tab.classList.toggle('is-collapsed', collapsed);
            }

            const btn = this.headerButtons[panel];
            if (btn) {
                btn.title = `${action} ${PANEL_LABEL[panel]}`;
                btn.setAttribute('aria-label', `${action} ${PANEL_LABEL[panel]}`);
                btn.setAttribute('aria-pressed', String(!collapsed));
                btn.classList.toggle('active', !collapsed);
            }
        });

        const fullscreen = this.isMapFullscreen();
        this.container.classList.toggle('map-maximized', fullscreen);
        if (this.fullscreenButton) {
            this.fullscreenButton.innerHTML = fullscreen
                ? '<i class="fa-solid fa-minimize" aria-hidden="true"></i>'
                : '<i class="fa-solid fa-maximize" aria-hidden="true"></i>';
            const label = fullscreen ? 'Show all panels (Ctrl+Shift+F)' : 'Fullscreen map – hide all panels (Ctrl+Shift+F)';
            this.fullscreenButton.title = label;
            this.fullscreenButton.setAttribute('aria-label', label);
            this.fullscreenButton.setAttribute('aria-pressed', String(fullscreen));
            this.fullscreenButton.classList.toggle('active', fullscreen);
        }

        this.scheduleMapResize();
        // Safety net for when no transitionend fires (reduced motion, a panel
        // already at its target size, or the tab being in the background).
        if (this.settleTimer !== null) window.clearTimeout(this.settleTimer);
        this.settleTimer = window.setTimeout(() => {
            this.settleTimer = null;
            this.resizeMapNow();
        }, 350);
    }

    // ------------------------------------------------------------------
    // Map resize tracking
    // ------------------------------------------------------------------

    private setupMapResizeTracking(): void {
        const mapEl = document.getElementById('map');
        if (mapEl && typeof ResizeObserver !== 'undefined') {
            // ResizeObserver already delivers at most once per rendering frame,
            // so resize synchronously: the canvas is updated before paint.
            this.resizeObserver = new ResizeObserver(() => this.resizeMapNow());
            this.resizeObserver.observe(mapEl);
        }

        // Final, exact resize once a panel's collapse/expand transition ends.
        PANELS.forEach(panel => {
            const panelEl = document.querySelector(PANEL_SELECTOR[panel]);
            panelEl?.addEventListener('transitionend', (e: Event) => {
                const te = e as TransitionEvent;
                if (te.target === panelEl && te.propertyName === 'flex-basis') {
                    this.resizeMapNow();
                }
            });
        });
    }

    /** Coalesce resize requests to at most one map.resize() per animation frame. */
    private scheduleMapResize(): void {
        if (this.resizeFrame !== null) return;
        this.resizeFrame = requestAnimationFrame(() => {
            this.resizeFrame = null;
            this.resizeMapNow();
        });
    }

    private resizeMapNow(): void {
        const map = this.getMap();
        if (!map || typeof map.resize !== 'function') return;
        const mapEl = document.getElementById('map');
        // Skip while the live view is hidden (display:none gives a 0x0 box).
        if (mapEl && (mapEl.clientWidth === 0 || mapEl.clientHeight === 0)) return;
        try {
            map.resize();
        } catch (error) {
            logger.warn('PanelCollapseManager', 'map.resize() failed:', error);
        }
    }

    // ------------------------------------------------------------------
    // Keyboard shortcut
    // ------------------------------------------------------------------

    private setupShortcut(): void {
        document.addEventListener('keydown', (e: KeyboardEvent) => {
            if (!(e.ctrlKey || e.metaKey) || !e.shiftKey || e.altKey) return;
            if (e.code !== 'KeyF' && e.key.toLowerCase() !== 'f') return;
            // Only while the live simulation view is on screen.
            // (display:none on the legacy container leaves it with no client rects).
            if (!this.container || this.container.getClientRects().length === 0) return;
            e.preventDefault();
            this.toggleAll();
        });
    }

    // ------------------------------------------------------------------
    // Persistence
    // ------------------------------------------------------------------

    private loadState(): CollapseState {
        const saved = storage.get<Partial<CollapseState>>(PanelCollapseManager.STORAGE_KEY);
        return {
            left: saved?.left === true,
            right: saved?.right === true,
            bottom: saved?.bottom === true,
        };
    }

    private saveState(): void {
        storage.set(PanelCollapseManager.STORAGE_KEY, { ...this.state });
    }
}
