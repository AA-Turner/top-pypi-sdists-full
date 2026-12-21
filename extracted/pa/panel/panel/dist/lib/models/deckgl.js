import { div } from "@bokehjs/core/dom";
import { isNumber } from "@bokehjs/core/util/types";
import { LayoutDOM, LayoutDOMView } from "@bokehjs/models/layouts/layout_dom";
import { ColumnDataSource } from "@bokehjs/models/sources/column_data_source";
import { debounce } from "debounce";
import { transform_cds_to_records } from "./data";
import { set_size } from "./layout";
import { GL } from "./lumagl";
import { await_resources, define_external_resources, load_resources, render_resource_error, } from "./resources";
import { makeTooltip } from "./tooltips";
const WEBGL_UNAVAILABLE = "This browser can't draw this map: WebGL is unavailable";
let _webgl2 = null;
// deck.gl 9 and MapLibre both need WebGL2. The probe context is released
// straight away because browsers cap the number of live contexts per page.
function webgl2_available() {
    if (_webgl2 == null) {
        try {
            const gl = document.createElement("canvas").getContext("webgl2");
            _webgl2 = gl != null;
            gl?.getExtension("WEBGL_lose_context")?.loseContext();
        }
        catch {
            _webgl2 = false;
        }
    }
    return _webgl2;
}
// deck.gl reports a failed device to onError and then rethrows it from a
// promise nobody awaits, which would surface as an uncaught page error.
const _reported = new WeakSet();
window.addEventListener("unhandledrejection", (event) => {
    if (event.reason instanceof Object && _reported.has(event.reason)) {
        event.preventDefault();
    }
});
function unavailable_el() {
    const el = div({ class: "deckgl-unavailable" });
    el.style.cssText = "display: flex; align-items: center; justify-content: center; text-align: center; width: 100%; height: 100%; padding: 1em; box-sizing: border-box; opacity: 0.7;";
    el.setAttribute("role", "status");
    el.textContent = WEBGL_UNAVAILABLE;
    return el;
}
function extractClasses() {
    // Get classes for registration from standalone deck.gl
    const classesDict = {};
    const deck = window.deck;
    const classes = Object.keys(deck).filter(x => x.charAt(0) === x.charAt(0).toUpperCase());
    for (const cls of classes) {
        classesDict[cls] = deck[cls];
    }
    const carto = window.CartoLibrary;
    const layers = Object.keys(carto.CARTO_LAYERS).filter(x => x.endsWith("Layer"));
    for (const layer of layers) {
        classesDict[layer] = carto.CARTO_LAYERS[layer];
    }
    return classesDict;
}
function extractFunctions() {
    const carto = window.CartoLibrary;
    const sources = Object.keys(carto.CARTO_SOURCES).filter(x => x.toLowerCase().endsWith("source"));
    const functionDict = {};
    for (const src of sources) {
        functionDict[src] = carto.CARTO_SOURCES[src];
    }
    return functionDict;
}
export class DeckGLPlotView extends LayoutDOMView {
    jsonConverter;
    deckGL;
    _connected;
    _map;
    _layer_map;
    _view_cb;
    _initialized = false;
    _unavailable = false;
    async lazy_initialize() {
        await super.lazy_initialize();
        const error = await await_resources(this.model);
        if (error != null) {
            render_resource_error(this, error, LayoutDOMView.prototype.render);
        }
        else if (this.jsonConverter == null) {
            // Loaded on demand, deck.gl only arrives after initialize() ran.
            this._init_converter();
        }
    }
    connect_signals() {
        super.connect_signals();
        const { data, mapbox_api_key, tooltip, configuration, layers, initialViewState, data_sources } = this.model.properties;
        this.on_change([mapbox_api_key, tooltip, configuration], () => this.rerender_());
        this.on_change([data], () => this.updateDeck());
        this.on_change([initialViewState], () => {
            this.updateDeck();
            this._jump_map(this.model.initialViewState);
        });
        this.on_change([layers], () => this._update_layers());
        this.on_change([data_sources], () => this._connect_sources(true));
        this._layer_map = {};
        this._connected = [];
        this._connect_sources();
    }
    remove() {
        this._dispose();
        super.remove();
    }
    _update_layers() {
        this._layer_map = {};
        this._update_data(true);
    }
    _connect_sources(render = false) {
        for (const cds of this.model.data_sources) {
            if (this._connected.indexOf(cds) < 0) {
                this.on_change(cds.properties.data, () => this._update_data(true));
                this._connected.push(cds);
            }
        }
        this._update_data(render);
    }
    initialize() {
        super.initialize();
        const view_timeout = this.model.throttle.view || 200;
        this._view_cb = debounce((event) => this._on_viewState_event(event), view_timeout, false);
        this._init_converter();
    }
    _init_converter() {
        if (window.deck?.JSONConverter) {
            const { CSVLoader, Tiles3DLoader } = window.loaders;
            window.loaders.registerLoaders([Tiles3DLoader, CSVLoader]);
            const jsonConverterConfiguration = {
                classes: extractClasses(),
                functions: extractFunctions(),
                // Will be resolved as `<enum-name>.<enum-value>`
                enumerations: {
                    COORDINATE_SYSTEM: window.deck.COORDINATE_SYSTEM,
                    GL,
                },
                // Constants that should be resolved with the provided values by JSON converter
                constants: {
                    Tiles3DLoader,
                },
            };
            this.jsonConverter = new window.deck.JSONConverter({
                configuration: jsonConverterConfiguration,
            });
        }
    }
    _update_data(render = true) {
        let n = 0;
        for (const layer of this.model.layers) {
            let cds;
            n += 1;
            if ((n - 1) in this._layer_map) {
                cds = this.model.data_sources[this._layer_map[n - 1]];
            }
            else if (!isNumber(layer.data)) {
                continue;
            }
            else {
                this._layer_map[n - 1] = layer.data;
                cds = this.model.data_sources[layer.data];
            }
            layer.data = transform_cds_to_records(cds);
        }
        if (render) {
            this.updateDeck();
        }
    }
    _on_click_event(event) {
        const click_state = {
            coordinate: event.coordinate,
            lngLat: event.coordinate,
            index: event.index,
        };
        if (event.layer) {
            click_state.layer = event.layer.id;
        }
        this.model.clickState = click_state;
    }
    _on_hover_event(event) {
        if (event.coordinate == null) {
            return;
        }
        const hover_state = {
            coordinate: event.coordinate,
            lngLat: event.coordinate,
            index: event.index,
        };
        if (event.layer) {
            hover_state.layer = event.layer.id;
        }
        this.model.hoverState = hover_state;
    }
    _on_viewState_event(event) {
        const view_state = { ...event.viewState };
        delete view_state.normalize;
        for (const p in view_state) {
            if (p.startsWith("transition")) {
                delete view_state[p];
            }
        }
        const viewport = new window.deck.WebMercatorViewport(view_state);
        view_state.nw = viewport.unproject([0, 0]);
        view_state.se = viewport.unproject([viewport.width, viewport.height]);
        this.model.viewState = view_state;
    }
    get child_models() {
        return [];
    }
    getData() {
        const hover_timeout = this.model.throttle.hover || 100;
        const hover_cb = debounce((event) => this._on_hover_event(event), hover_timeout, false);
        const data = {
            ...this.model.data,
            layers: this.model.layers,
            initialViewState: this.model.initialViewState,
            onViewStateChange: (event) => this._sync_viewstate(event),
            onClick: (event) => this._on_click_event(event),
            onHover: hover_cb,
        };
        return data;
    }
    _sync_viewstate(event) {
        this._jump_map(event.viewState);
        this._view_cb(event);
    }
    _map_camera(view_state) {
        if (view_state?.longitude == null || view_state?.latitude == null) {
            return {};
        }
        const { longitude, latitude, ...rest } = view_state;
        return { center: [longitude, latitude], ...rest };
    }
    _jump_map(view_state) {
        // deck.gl does not emit onViewStateChange when a new initialViewState is
        // applied, so the separate MapLibre basemap has to be moved explicitly.
        const camera = this._map_camera(view_state);
        if (this._map && camera.center) {
            this._map.jumpTo(camera);
        }
    }
    rerender_() {
        // Can be removed when Bokeh>3.7 (see https://github.com/holoviz/panel/pull/7815)
        if (this.rerender) {
            this.rerender();
        }
        else {
            this.render();
            this.r_after_render();
        }
    }
    updateDeck() {
        if (!this.deckGL) {
            this.rerender_();
            return;
        }
        const data = this.getData();
        if (window.deck.updateDeck) {
            window.deck.updateDeck(data, this.deckGL);
        }
        else {
            const results = this.jsonConverter.convert(data);
            this.deckGL.setProps(results);
        }
    }
    createDeck({ mapboxApiKey, container, jsonInput, tooltip }) {
        let deckgl;
        try {
            let configuration;
            if (this.model.configuration) {
                configuration = eval(`(${this.model.configuration})`);
            }
            else {
                configuration = null;
            }
            this.jsonConverter.mergeConfiguration(configuration);
            const props = this.jsonConverter.convert(jsonInput);
            const getTooltip = makeTooltip(tooltip, props.layers);
            if (props.mapStyle == null) {
                props.map = null;
            }
            else if (props.mapStyle.includes("carto")) {
                // Positioned up front rather than on deck.gl's first view state
                // change, which only comes once its WebGL device has initialized.
                try {
                    this._map = new window.maplibregl.Map({
                        container,
                        style: props.mapStyle,
                        interactive: false,
                        ...this._map_camera(props.initialViewState),
                    });
                }
                catch (err) {
                    if (!/webgl/i.test(String(err))) {
                        throw err;
                    }
                    console.warn(err);
                    this._unavailable = true;
                    return;
                }
                props.controller = true;
                props.map = null;
                delete props.mapStyle;
            }
            else {
                props.map = window.mapboxgl;
                props.mapboxApiAccessToken = mapboxApiKey;
            }
            deckgl = new window.deck.DeckGL({
                ...props,
                container,
                getTooltip,
                onError: (error, layer) => this._on_deck_error(deckgl, error, layer),
                height: "100%",
                width: "100%",
            });
        }
        catch (err) {
            console.error(err);
        }
        return deckgl;
    }
    _on_deck_error(deck, error, layer) {
        // Without a device deck.gl could not create its WebGL context, so
        // nothing will ever be drawn.
        if (layer == null && deck != null && deck.device == null) {
            console.warn(error);
            if (error instanceof Object) {
                _reported.add(error);
            }
            if (deck === this.deckGL) {
                this._render_unavailable();
            }
        }
        else {
            console.error(error);
        }
    }
    _dispose() {
        // finalize() leaves deck.gl's context alive until it is collected, and
        // Chrome evicts the oldest contexts, e.g. another pane's, past its limit.
        const gl = this.deckGL?.device?.gl;
        this.deckGL?.finalize();
        gl?.getExtension("WEBGL_lose_context")?.loseContext();
        this.deckGL = null;
        this._map?.remove();
        this._map = null;
    }
    _render_unavailable() {
        this._dispose();
        const container = div({ class: "deckgl" });
        set_size(container, this.model, false);
        container.appendChild(unavailable_el());
        this.shadow_el.querySelector(".deckgl")?.remove();
        this.shadow_el.appendChild(container);
    }
    render() {
        super.render();
        this._dispose();
        if (!webgl2_available()) {
            this._render_unavailable();
            return;
        }
        const container = div({ class: "deckgl" });
        set_size(container, this.model, false);
        const MAPBOX_API_KEY = this.model.mapbox_api_key;
        const tooltip = this.model.tooltip;
        const data = this.getData();
        if (window.deck.createDeck) {
            this.deckGL = window.deck.createDeck({
                mapboxApiKey: MAPBOX_API_KEY,
                container,
                jsonInput: data,
                tooltip,
            });
        }
        else {
            this.deckGL = this.createDeck({
                mapboxApiKey: MAPBOX_API_KEY,
                container,
                jsonInput: data,
                tooltip,
            });
        }
        if (this._unavailable) {
            this._unavailable = false;
            this._render_unavailable();
            return;
        }
        this.shadow_el.appendChild(container);
        this._initialized = false;
    }
    resize() {
        if (this.deckGL == null) {
            return;
        }
        this.deckGL.redraw(true);
        if (this._map) {
            this._map.resize();
        }
    }
    after_layout() {
        super.after_layout();
        if (!this._initialized) {
            this.resize();
        }
        this._initialized = true;
    }
    after_resize() {
        super.after_resize();
        this.resize();
    }
}
export class DeckGLPlot extends LayoutDOM {
    constructor(attrs) {
        super(attrs);
    }
    static __module__ = "panel.models.deckgl";
    static {
        this.prototype.default_view = DeckGLPlotView;
        this.define(({ Any, List, Str, Ref }) => ({
            data: [Any, {}],
            data_sources: [List(Ref(ColumnDataSource)), []],
            clickState: [Any, {}],
            hoverState: [Any, {}],
            initialViewState: [Any, {}],
            layers: [List(Any), []],
            mapbox_api_key: [Str, ""],
            throttle: [Any, {}],
            tooltip: [Any, true],
            configuration: [Str, ""],
            viewState: [Any, {}],
        }));
        this.override({
            height: 400,
            width: 600,
        });
        define_external_resources(this);
    }
    initialize() {
        super.initialize();
        load_resources(this);
    }
}
//# sourceMappingURL=deckgl.js.map