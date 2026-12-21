import type * as p from "@bokehjs/core/properties";
import type { Model } from "@bokehjs/model";
import { Tabs as BkTabs, TabsView as BkTabsView } from "@bokehjs/models/layouts/tabs";
import { Plot } from "@bokehjs/models/plots/plot";
import type { UIElementView } from "@bokehjs/models/ui/ui_element";
export declare class TabsView extends BkTabsView {
    model: Tabs;
    private _children_update;
    private _hidden_ranges;
    private _tab_plots;
    private _disconnect_document;
    private _on_document_change;
    update_children(): Promise<void>;
    connect_signals(): void;
    disconnect_signals(): void;
    protected _plots(child: Model): Plot[];
    update_active(): void;
    protected _update_hidden_ranges(): void;
    protected _active_child_view(): UIElementView | undefined;
    protected _update_child_visibility(): void;
    get is_visible(): boolean;
    render(): void;
    update_zindex(): void;
    _after_layout(): void;
    _update_layout(): void;
}
export declare namespace Tabs {
    type Attrs = p.AttrsOf<Props>;
    type Props = BkTabs.Props;
}
export interface Tabs extends BkTabs.Attrs {
}
export declare class Tabs extends BkTabs {
    properties: Tabs.Props;
    static __module__: string;
}
//# sourceMappingURL=tabs.d.ts.map