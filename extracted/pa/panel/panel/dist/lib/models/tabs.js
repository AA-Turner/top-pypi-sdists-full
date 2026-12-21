import * as tabs from "@bokehjs/styles/tabs.css";
import { RangesUpdate } from "@bokehjs/core/bokeh_events";
import { is_equal } from "@bokehjs/core/util/eq";
import { ModelChangedEvent } from "@bokehjs/document/events";
import { Container } from "@bokehjs/core/layout/grid";
import { Location } from "@bokehjs/core/enums";
import { GridAlignmentLayout } from "@bokehjs/models/layouts/alignments";
import { Tabs as BkTabs, TabsView as BkTabsView } from "@bokehjs/models/layouts/tabs";
import { LayoutDOMView } from "@bokehjs/models/layouts/layout_dom";
import { Plot } from "@bokehjs/models/plots/plot";
function show(element) {
    element.style.visibility = "";
    element.style.opacity = "";
    element.style.pointerEvents = "auto";
    element.removeAttribute("aria-hidden");
}
function hide(element) {
    element.style.visibility = "hidden";
    element.style.opacity = "0";
    element.style.pointerEvents = "none";
    element.setAttribute("aria-hidden", "true");
}
function plots(model) {
    return [...model.references()].filter((ref) => ref instanceof Plot);
}
function range_values(plot) {
    const { x_range, y_range } = plot;
    return [x_range.start, x_range.end, y_range.start, y_range.end];
}
export class TabsView extends BkTabsView {
    _children_update = Promise.resolve();
    // A plot in a hidden tab has no view, so it is not told when a plot
    // in another tab changes the ranges they share.
    _hidden_ranges = new Map();
    // A property can lose its last reference even when its new value contains no models.
    _tab_plots = null;
    _disconnect_document = null;
    _on_document_change = (event) => {
        if (this._tab_plots != null && event instanceof ModelChangedEvent && event.model.property(event.attr).may_have_refs) {
            this._tab_plots = null;
            // A plot added to a hidden tab needs its ranges recorded before
            // they can change
            const disconnect = this._disconnect_document;
            queueMicrotask(() => {
                if (disconnect === this._disconnect_document) {
                    this._update_hidden_ranges();
                }
            });
        }
    };
    // build_views is not reentrant
    update_children() {
        const update = this._children_update.then(() => super.update_children());
        this._children_update = update.catch(() => { });
        return update;
    }
    connect_signals() {
        super.connect_signals();
        const doc = this.model.document;
        if (doc != null) {
            doc.on_change(this._on_document_change);
            this._disconnect_document = () => doc.remove_on_change(this._on_document_change);
        }
        this.on_transitive_change(this.model.properties.tabs, () => {
            this._update_headers();
            this.update_active();
        }, { signal: (tab) => tab.properties.title.change });
        let view = this;
        while (view != null) {
            if (view.model.type.endsWith("Tabs")) {
                view.connect(view.model.properties.active.change, () => this.update_active());
            }
            view = view.parent || view._parent; // Handle ReactiveHTML
        }
    }
    disconnect_signals() {
        this._disconnect_document?.();
        this._disconnect_document = null;
        this._tab_plots = null;
        this._hidden_ranges.clear();
        super.disconnect_signals();
    }
    _plots(child) {
        if (this._tab_plots == null) {
            this._tab_plots = new Map();
        }
        let tab_plots = this._tab_plots.get(child);
        if (tab_plots == null) {
            tab_plots = plots(child);
            this._tab_plots.set(child, tab_plots);
        }
        return tab_plots;
    }
    update_active() {
        super.update_active();
        this._update_child_visibility();
        this.update_zindex();
        this._update_hidden_ranges();
    }
    _update_hidden_ranges() {
        const active = this.is_visible ? this.model.tabs[this.model.active]?.child : undefined;
        const hidden_ranges = new Map();
        for (const tab of this.model.tabs) {
            for (const plot of this._plots(tab.child)) {
                const previous = this._hidden_ranges.get(plot);
                const current = range_values(plot);
                if (tab.child !== active) {
                    hidden_ranges.set(plot, previous ?? current);
                }
                else if (previous == null || is_equal(previous, current)) {
                    continue;
                }
                else if (!current.every(Number.isFinite)) {
                    // Layout may still need to resolve the unlinked axis.
                    hidden_ranges.set(plot, previous);
                }
                else {
                    const [x0, x1, y0, y1] = current;
                    plot.trigger_event(new RangesUpdate(x0, x1, y0, y1));
                }
            }
        }
        this._hidden_ranges = hidden_ranges;
    }
    _active_child_view() {
        const tab = this.model.tabs[this.model.active];
        if (tab == null) {
            return undefined;
        }
        return this.child_views.find((child_view) => child_view.model == tab.child);
    }
    _update_child_visibility() {
        const { child_views } = this;
        for (const child_view of child_views) {
            if (child_view != null) {
                hide(child_view.el);
            }
        }
        const active = this._active_child_view();
        if (active != null) {
            show(active.el);
        }
    }
    get is_visible() {
        let parent = this.parent;
        let current_view = this;
        while (parent != null) {
            if (parent.model.type.endsWith("Tabs")) {
                if (parent._active_child_view() !== current_view) {
                    return false;
                }
            }
            current_view = parent;
            parent = parent.parent || parent._parent; // Handle ReactiveHTML
        }
        return true;
    }
    render() {
        super.render();
        this.update_zindex();
    }
    update_zindex() {
        const { child_views } = this;
        for (const child_view of child_views) {
            if (child_view != null && child_view.el != null) {
                child_view.el.style.zIndex = "";
            }
        }
        if (this.is_visible) {
            const active = this._active_child_view();
            if (active != null && active.el != null) {
                active.el.style.zIndex = "1";
            }
        }
    }
    _after_layout() {
        LayoutDOMView.prototype._after_layout.call(this);
        this._update_child_visibility();
        this._update_hidden_ranges();
    }
    _update_layout() {
        LayoutDOMView.prototype._update_layout.call(this);
        const loc = this.model.tabs_location;
        this.class_list.remove([...Location].map((loc) => tabs[loc]));
        this.class_list.add(tabs[loc]);
        const layoutable = new Container();
        for (const view of this.child_views) {
            if (view == undefined) {
                continue;
            }
            view.style.append(":host", { grid_area: "stack" });
            if (view instanceof LayoutDOMView && view.layout != null) {
                layoutable.add({ r0: 0, c0: 0, r1: 1, c1: 1 }, view);
            }
        }
        if (layoutable.size != 0) {
            this.layout = new GridAlignmentLayout(layoutable);
            this.layout.set_sizing();
        }
        else {
            delete this.layout;
        }
    }
}
export class Tabs extends BkTabs {
    static __module__ = "panel.models.tabs";
    static {
        this.prototype.default_view = TabsView;
    }
}
//# sourceMappingURL=tabs.js.map