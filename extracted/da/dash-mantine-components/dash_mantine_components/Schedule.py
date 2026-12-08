# AUTO GENERATED FILE - DO NOT EDIT

import typing  # noqa: F401
from typing_extensions import TypedDict, NotRequired, Literal # noqa: F401
from dash.development.base_component import Component, _explicitize_args
try:
    from dash.types import NumberType  # noqa: F401
except ImportError:
    # Backwards compatibility for dash<=4.1.0
    if typing.TYPE_CHECKING:
        raise
    NumberType = typing.Union[  # noqa: F401
        typing.SupportsFloat, typing.SupportsInt, typing.SupportsComplex
    ]

ComponentSingleType = typing.Union[str, int, float, Component, None]
ComponentType = typing.Union[
    ComponentSingleType,
    typing.Sequence[ComponentSingleType],
]


class Schedule(Component):
    """A Schedule component.


Keyword arguments:

- id (string; optional):
    Unique ID to identify this component in Dash callbacks.

- aria-* (string; optional):
    Wild card aria attributes.

- attributes (boolean | number | string | dict | list; optional):
    Passes attributes to inner elements of a component.  See Styles
    API docs.

- bd (string | number | dict; optional):
    Border – Accepts CSS values or a dict for responsive styles.

- bdrs (string | number | dict; optional):
    Border radius – Accepts theme radius keys, CSS values, or a dict
    for responsive styles.

- bg (string | dict; optional):
    Background – Accepts theme color keys, CSS values, or a dict for
    responsive styles.

- bga (dict; optional):
    Background attachment – Accepts CSS values or a dict for
    responsive styles.

- bgp (string | number | dict; optional):
    Background position – Accepts CSS values or a dict for responsive
    styles.

- bgr (dict; optional):
    Background repeat – Accepts CSS values or a dict for responsive
    styles.

- bgsz (string | number | dict; optional):
    Background size – Accepts CSS values or a dict for responsive
    styles.

- bottom (string | number | dict; optional):
    Bottom offset – Accepts CSS values or a dict for responsive
    styles.

- c (string | dict; optional):
    Color – Accepts theme color keys, CSS values, or a dict for
    responsive styles.

- className (string; optional):
    Class added to the root element, if applicable.

- classNames (dict; optional):
    Adds custom CSS class names to inner elements of a component.  See
    Styles API docs.

- darkHidden (boolean; optional):
    Determines whether component should be hidden in dark color scheme
    with `display: none`.

- data-* (string; optional):
    Wild card data attributes.

- date (string; optional):
    Date to display.

- dayViewProps (dict; optional):
    Props passed to the day view.

    `dayViewProps` is a dict with keys:

    - startTime (string; optional)

    - endTime (string; optional)

    - intervalMinutes (number; optional)

    - withSubHourGridLines (boolean; optional)

    - eventOverlapMode (a value equal to: 'columns', 'cascade'; optional)

    - eventOverlapRaiseDelay (number; optional)

    - withAllDaySlot (boolean; optional)

    - locale (string; optional)

    - radius (string; optional)

    - slotLabelFormat (string; optional)

    - slotLabelInterval (number; optional)

    - headerFormat (string; optional)

    - withCurrentTimeIndicator (boolean; optional)

    - withCurrentTimeBubble (boolean; optional)

    - withHeader (boolean; optional)

    - slotHeight (string | number; optional)

    - allDaySlotHeight (string | number; optional)

    - highlightBusinessHours (boolean; optional)

    - businessHours (list of 2 elements: [string, string]; optional)

    - withEventsDragAndDrop (boolean; optional)

    - eventDragInterval (number; optional)

    - withInteractiveBackgroundEvents (boolean; optional)

    - withDragSlotSelect (boolean; optional)

    - mode (a value equal to: 'default', 'static'; optional)

    - startScrollTime (string; optional)

    - withEventResize (boolean; optional)

    - eventResizeInterval (number; optional)

    - recurrenceExpansionLimit (number; optional)

    - withAgenda (boolean; optional)

- display (dict; optional):
    Display – Accepts CSS values or a dict for responsive styles.

- eventClickData (boolean | number | string | dict | list; optional):
    Data for the event most recently clicked.

- events (list of boolean | number | string | dict | lists; optional):
    Meetings to display in the calendar.

- ff (string | dict; optional):
    Font family – Accepts CSS values or a dict for responsive styles.

- flex (string | number | dict; optional):
    Flex – Accepts CSS values or a dict for responsive styles.

- fs (dict; optional):
    Font style – Accepts CSS values or a dict for responsive styles.

- fw (number | dict; optional):
    Font weight – Accepts CSS values or a dict for responsive styles.

- fz (string | number | dict; optional):
    Font size – Accepts theme font size keys, CSS values, or a dict
    for responsive styles.

- h (string | number | dict; optional):
    Height – Accepts theme spacing keys, CSS values, or a dict for
    responsive styles.

- hiddenFrom (string; optional):
    Breakpoint above which the component is hidden with `display:
    none`.

- inset (string | number | dict; optional):
    Inset – Accepts CSS values or a dict for responsive styles.

- labels (dict; optional):
    Labels override for i18n.

    `labels` is a dict with keys:

    - day (string; optional)

    - week (string; optional)

    - month (string; optional)

    - year (string; optional)

    - allDay (string; optional)

    - weekday (string; optional)

    - timeSlot (string; optional)

    - today (string; optional)

    - next (string; optional)

    - previous (string; optional)

    - more (string; optional)

    - selectMonth (string; optional)

    - selectYear (string; optional)

    - switchToDayView (string; optional)

    - switchToWeekView (string; optional)

    - switchToMonthView (string; optional)

    - switchToYearView (string; optional)

    - viewSelectLabel (string; optional)

    - noEvents (string; optional)

    - moreLabel (optional)

    - resource (string; optional)

    - resources (string; optional)

    - resourceSlot (string; optional)

    - agenda (string; optional)

- layout (a value equal to: 'default', 'responsive'; optional):
    Layout mode.

- left (string | number | dict; optional):
    Left offset – Accepts CSS values or a dict for responsive styles.

- lh (string | number | dict; optional):
    Line height – Accepts theme line height keys, CSS values, or a
    dict for responsive styles.

- lightHidden (boolean; optional):
    Determines whether component should be hidden in light color
    scheme with `display: none`.

- loading_state (dict; optional):
    Object that holds the loading state object coming from
    dash-renderer. For use with dash<3.

    `loading_state` is a dict with keys:

    - is_loading (boolean; required):
        Determines if the component is loading or not.

    - prop_name (string; required):
        Holds which property is loading.

    - component_name (string; required):
        Holds the name of the component that is loading.

- locale (string; optional):
    Locale for date formatting.

- lts (string | number | dict; optional):
    Letter spacing – Accepts CSS values or a dict for responsive
    styles.

- m (string | number | dict; optional):
    Margin – Accepts theme spacing keys, CSS values, or a dict for
    responsive styles.

- mah (string | number | dict; optional):
    Maximum height – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- maw (string | number | dict; optional):
    Maximum width – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- mb (string | number | dict; optional):
    Margin bottom – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- me (string | number | dict; optional):
    Margin inline end – Accepts theme spacing keys, CSS values, or a
    dict for responsive styles.

- mie (number; optional):
    MarginInlineEnd, theme key: theme.spacing.

- mih (string | number | dict; optional):
    Minimum height – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- mis (number; optional):
    MarginInlineStart, theme key: theme.spacing.

- miw (string | number | dict; optional):
    Minimum width – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- ml (string | number | dict; optional):
    Margin left – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- mobileMonthViewProps (dict; optional):
    Props passed to the mobile month view.

    `mobileMonthViewProps` is a dict with keys:

    - withWeekNumbers (boolean; optional)

    - withWeekDays (boolean; optional)

    - locale (string; optional)

    - firstDayOfWeek (a value equal to: 0, 2, 1, 3, 4, 5, 6; optional)

    - weekdayFormat (string; optional)

    - weekendDays (list of a value equal to: 0, 2, 1, 3, 4, 5, 6s; optional)

    - withWeekendDays (boolean; optional)

    - consistentWeeks (boolean; optional)

    - highlightToday (boolean; optional)

    - radius (string; optional)

    - withOutsideDays (boolean; optional)

    - labels (dict; optional)

        `labels` is a dict with keys:

        - day (string; optional)

        - week (string; optional)

        - month (string; optional)

        - year (string; optional)

        - allDay (string; optional)

        - weekday (string; optional)

        - timeSlot (string; optional)

        - today (string; optional)

        - next (string; optional)

        - previous (string; optional)

        - more (string; optional)

        - selectMonth (string; optional)

        - selectYear (string; optional)

        - switchToDayView (string; optional)

        - switchToWeekView (string; optional)

        - switchToMonthView (string; optional)

        - switchToYearView (string; optional)

        - viewSelectLabel (string; optional)

        - noEvents (string; optional)

        - moreLabel (optional)

        - resource (string; optional)

        - resources (string; optional)

        - resourceSlot (string; optional)

        - agenda (string; optional)

    - mode (a value equal to: 'default', 'static'; optional)

    - eventsHeaderFormat (string; optional)

    - recurrenceExpansionLimit (number; optional)

    - eventTimeFormat (string; optional)

- mod (string | dict | list of string | dicts; optional):
    Element modifiers transformed into `data-` attributes. For
    example: \"xl\" or {\"data-size\": \"xl\"}. Can also be a list of
    strings or dicts for multiple modifiers. Falsy values are removed.

- monthViewProps (dict; optional):
    Props passed to the month view.

    `monthViewProps` is a dict with keys:

    - withWeekNumbers (boolean; optional)

    - withWeekDays (boolean; optional)

    - withWeekendDays (boolean; optional)

    - locale (string; optional)

    - firstDayOfWeek (a value equal to: 0, 2, 1, 3, 4, 5, 6; optional)

    - weekdayFormat (string; optional)

    - consistentWeeks (boolean; optional)

    - highlightToday (boolean; optional)

    - radius (string; optional)

    - withOutsideDays (boolean; optional)

    - withHeader (boolean; optional)

    - withEventsDragAndDrop (boolean; optional)

    - withInteractiveBackgroundEvents (boolean; optional)

    - withDragSlotSelect (boolean; optional)

    - mode (a value equal to: 'default', 'static'; optional)

    - recurrenceExpansionLimit (number; optional)

    - maxEventsPerDay (number; optional)

    - withAgenda (boolean; optional)

    - eventTimeFormat (string; optional)

- mr (string | number | dict; optional):
    Margin right – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- ms (string | number | dict; optional):
    Margin inline start – Accepts theme spacing keys, CSS values, or a
    dict for responsive styles.

- mt (string | number | dict; optional):
    Margin top – Accepts theme spacing keys, CSS values, or a dict for
    responsive styles.

- mx (string | number | dict; optional):
    Margin inline – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- my (string | number | dict; optional):
    Margin block – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- opacity (string | number | dict; optional):
    Opacity – Accepts CSS values or a dict for responsive styles.

- p (string | number | dict; optional):
    Padding – Accepts theme spacing keys, CSS values, or a dict for
    responsive styles.

- pb (string | number | dict; optional):
    Padding bottom – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- pe (string | number | dict; optional):
    Padding inline end – Accepts theme spacing keys, CSS values, or a
    dict for responsive styles.

- pie (number; optional):
    PaddingInlineEnd, theme key: theme.spacing.

- pis (number; optional):
    PaddingInlineStart, theme key: theme.spacing.

- pl (string | number | dict; optional):
    Padding left – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- pos (dict; optional):
    Position – Accepts CSS values or a dict for responsive styles.

- pr (string | number | dict; optional):
    Padding right – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- ps (string | number | dict; optional):
    Padding inline start – Accepts theme spacing keys, CSS values, or
    a dict for responsive styles.

- pt (string | number | dict; optional):
    Padding top – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- px (string | number | dict; optional):
    Padding inline – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- py (string | number | dict; optional):
    Padding block – Accepts theme spacing keys, CSS values, or a dict
    for responsive styles.

- radius (string | number; optional):
    Border radius.

- recurrenceExpansionLimit (number; optional):
    Maximum number of generated recurring instances.

- right (string | number | dict; optional):
    Right offset – Accepts CSS values or a dict for responsive styles.

- styles (boolean | number | string | dict | list; optional):
    Adds inline styles directly to inner elements of a component.  See
    Styles API docs.

- ta (dict; optional):
    Text align – Accepts CSS values or a dict for responsive styles.

- tabIndex (number; optional):
    tab-index.

- td (string | number | dict; optional):
    Text decoration – Accepts CSS values or a dict for responsive
    styles.

- top (string | number | dict; optional):
    Top offset – Accepts CSS values or a dict for responsive styles.

- tt (dict; optional):
    Text transform – Accepts CSS values or a dict for responsive
    styles.

- unstyled (boolean; optional):
    Remove all Mantine styling from the component.

- variant (string; optional):
    variant.

- view (a value equal to: 'day', 'week', 'month', 'year'; optional):
    Calendar view.

- visibleFrom (string; optional):
    Breakpoint below which the component is hidden with `display:
    none`.

- w (string | number | dict; optional):
    Width – Accepts theme spacing keys, CSS values, or a dict for
    responsive styles.

- weekViewProps (dict; optional):
    Props passed to the week view.

    `weekViewProps` is a dict with keys:

    - startTime (string; optional)

    - endTime (string; optional)

    - intervalMinutes (number; optional)

    - withSubHourGridLines (boolean; optional)

    - firstDayOfWeek (a value equal to: 0, 2, 1, 3, 4, 5, 6; optional)

    - weekdayFormat (string; optional)

    - weekendDays (list of a value equal to: 0, 2, 1, 3, 4, 5, 6s; optional)

    - withWeekendDays (boolean; optional)

    - eventOverlapMode (a value equal to: 'columns', 'cascade'; optional)

    - eventOverlapRaiseDelay (number; optional)

    - highlightToday (boolean; optional)

    - radius (string; optional)

    - locale (string; optional)

    - withWeekNumber (boolean; optional)

    - withCurrentTimeIndicator (boolean; optional)

    - withCurrentTimeBubble (boolean; optional)

    - forceCurrentTimeIndicator (boolean; optional)

    - withAllDaySlots (boolean; optional)

    - withHeader (boolean; optional)

    - weekLabelFormat (string; optional)

    - slotHeight (string | number; optional)

    - allDaySlotHeight (string | number; optional)

    - highlightBusinessHours (boolean; optional)

    - businessHours (list of 2 elements: [string, string]; optional)

    - withEventsDragAndDrop (boolean; optional)

    - eventDragInterval (number; optional)

    - withInteractiveBackgroundEvents (boolean; optional)

    - withDragSlotSelect (boolean; optional)

    - mode (a value equal to: 'default', 'static'; optional)

    - startScrollTime (string; optional)

    - withEventResize (boolean; optional)

    - eventResizeInterval (number; optional)

    - recurrenceExpansionLimit (number; optional)

    - withAgenda (boolean; optional)

    - eventTimeFormat (string; optional)

- withAgenda (boolean; optional):
    Whether to display the agenda button.

- yearViewProps (dict; optional):
    Props passed to the year view.

    `yearViewProps` is a dict with keys:

    - radius (string; optional)

    - highlightToday (boolean; optional)

    - withHeader (boolean; optional)

    - mode (a value equal to: 'default', 'static'; optional)

    - recurrenceExpansionLimit (number; optional)"""
    _children_props: typing.List[str] = []
    _base_nodes = ['children']
    _namespace = 'dash_mantine_components'
    _type = 'Schedule'
    DayViewProps = TypedDict(
        "DayViewProps",
            {
            "startTime": NotRequired[str],
            "endTime": NotRequired[str],
            "intervalMinutes": NotRequired[NumberType],
            "withSubHourGridLines": NotRequired[bool],
            "eventOverlapMode": NotRequired[Literal["columns", "cascade"]],
            "eventOverlapRaiseDelay": NotRequired[NumberType],
            "withAllDaySlot": NotRequired[bool],
            "locale": NotRequired[str],
            "radius": NotRequired[str],
            "slotLabelFormat": NotRequired[str],
            "slotLabelInterval": NotRequired[NumberType],
            "headerFormat": NotRequired[str],
            "withCurrentTimeIndicator": NotRequired[bool],
            "withCurrentTimeBubble": NotRequired[bool],
            "withHeader": NotRequired[bool],
            "slotHeight": NotRequired[typing.Union[str, NumberType]],
            "allDaySlotHeight": NotRequired[typing.Union[str, NumberType]],
            "highlightBusinessHours": NotRequired[bool],
            "businessHours": NotRequired[typing.Tuple[str, str]],
            "withEventsDragAndDrop": NotRequired[bool],
            "eventDragInterval": NotRequired[NumberType],
            "withInteractiveBackgroundEvents": NotRequired[bool],
            "withDragSlotSelect": NotRequired[bool],
            "mode": NotRequired[Literal["default", "static"]],
            "startScrollTime": NotRequired[str],
            "withEventResize": NotRequired[bool],
            "eventResizeInterval": NotRequired[NumberType],
            "recurrenceExpansionLimit": NotRequired[NumberType],
            "withAgenda": NotRequired[bool]
        }
    )

    WeekViewProps = TypedDict(
        "WeekViewProps",
            {
            "startTime": NotRequired[str],
            "endTime": NotRequired[str],
            "intervalMinutes": NotRequired[NumberType],
            "withSubHourGridLines": NotRequired[bool],
            "firstDayOfWeek": NotRequired[Literal[0, 2, 1, 3, 4, 5, 6]],
            "weekdayFormat": NotRequired[str],
            "weekendDays": NotRequired[typing.Sequence[Literal[0, 2, 1, 3, 4, 5, 6]]],
            "withWeekendDays": NotRequired[bool],
            "eventOverlapMode": NotRequired[Literal["columns", "cascade"]],
            "eventOverlapRaiseDelay": NotRequired[NumberType],
            "highlightToday": NotRequired[bool],
            "radius": NotRequired[str],
            "locale": NotRequired[str],
            "withWeekNumber": NotRequired[bool],
            "withCurrentTimeIndicator": NotRequired[bool],
            "withCurrentTimeBubble": NotRequired[bool],
            "forceCurrentTimeIndicator": NotRequired[bool],
            "withAllDaySlots": NotRequired[bool],
            "withHeader": NotRequired[bool],
            "weekLabelFormat": NotRequired[str],
            "slotHeight": NotRequired[typing.Union[str, NumberType]],
            "allDaySlotHeight": NotRequired[typing.Union[str, NumberType]],
            "highlightBusinessHours": NotRequired[bool],
            "businessHours": NotRequired[typing.Tuple[str, str]],
            "withEventsDragAndDrop": NotRequired[bool],
            "eventDragInterval": NotRequired[NumberType],
            "withInteractiveBackgroundEvents": NotRequired[bool],
            "withDragSlotSelect": NotRequired[bool],
            "mode": NotRequired[Literal["default", "static"]],
            "startScrollTime": NotRequired[str],
            "withEventResize": NotRequired[bool],
            "eventResizeInterval": NotRequired[NumberType],
            "recurrenceExpansionLimit": NotRequired[NumberType],
            "withAgenda": NotRequired[bool],
            "eventTimeFormat": NotRequired[str]
        }
    )

    MonthViewProps = TypedDict(
        "MonthViewProps",
            {
            "withWeekNumbers": NotRequired[bool],
            "withWeekDays": NotRequired[bool],
            "withWeekendDays": NotRequired[bool],
            "locale": NotRequired[str],
            "firstDayOfWeek": NotRequired[Literal[0, 2, 1, 3, 4, 5, 6]],
            "weekdayFormat": NotRequired[str],
            "consistentWeeks": NotRequired[bool],
            "highlightToday": NotRequired[bool],
            "radius": NotRequired[str],
            "withOutsideDays": NotRequired[bool],
            "withHeader": NotRequired[bool],
            "withEventsDragAndDrop": NotRequired[bool],
            "withInteractiveBackgroundEvents": NotRequired[bool],
            "withDragSlotSelect": NotRequired[bool],
            "mode": NotRequired[Literal["default", "static"]],
            "recurrenceExpansionLimit": NotRequired[NumberType],
            "maxEventsPerDay": NotRequired[NumberType],
            "withAgenda": NotRequired[bool],
            "eventTimeFormat": NotRequired[str]
        }
    )

    YearViewProps = TypedDict(
        "YearViewProps",
            {
            "radius": NotRequired[str],
            "highlightToday": NotRequired[bool],
            "withHeader": NotRequired[bool],
            "mode": NotRequired[Literal["default", "static"]],
            "recurrenceExpansionLimit": NotRequired[NumberType]
        }
    )

    Labels = TypedDict(
        "Labels",
            {
            "day": NotRequired[str],
            "week": NotRequired[str],
            "month": NotRequired[str],
            "year": NotRequired[str],
            "allDay": NotRequired[str],
            "weekday": NotRequired[str],
            "timeSlot": NotRequired[str],
            "today": NotRequired[str],
            "next": NotRequired[str],
            "previous": NotRequired[str],
            "more": NotRequired[str],
            "selectMonth": NotRequired[str],
            "selectYear": NotRequired[str],
            "switchToDayView": NotRequired[str],
            "switchToWeekView": NotRequired[str],
            "switchToMonthView": NotRequired[str],
            "switchToYearView": NotRequired[str],
            "viewSelectLabel": NotRequired[str],
            "noEvents": NotRequired[str],
            "moreLabel": NotRequired[typing.Any],
            "resource": NotRequired[str],
            "resources": NotRequired[str],
            "resourceSlot": NotRequired[str],
            "agenda": NotRequired[str]
        }
    )

    MobileMonthViewPropsLabels = TypedDict(
        "MobileMonthViewPropsLabels",
            {
            "day": NotRequired[str],
            "week": NotRequired[str],
            "month": NotRequired[str],
            "year": NotRequired[str],
            "allDay": NotRequired[str],
            "weekday": NotRequired[str],
            "timeSlot": NotRequired[str],
            "today": NotRequired[str],
            "next": NotRequired[str],
            "previous": NotRequired[str],
            "more": NotRequired[str],
            "selectMonth": NotRequired[str],
            "selectYear": NotRequired[str],
            "switchToDayView": NotRequired[str],
            "switchToWeekView": NotRequired[str],
            "switchToMonthView": NotRequired[str],
            "switchToYearView": NotRequired[str],
            "viewSelectLabel": NotRequired[str],
            "noEvents": NotRequired[str],
            "moreLabel": NotRequired[typing.Any],
            "resource": NotRequired[str],
            "resources": NotRequired[str],
            "resourceSlot": NotRequired[str],
            "agenda": NotRequired[str]
        }
    )

    MobileMonthViewProps = TypedDict(
        "MobileMonthViewProps",
            {
            "withWeekNumbers": NotRequired[bool],
            "withWeekDays": NotRequired[bool],
            "locale": NotRequired[str],
            "firstDayOfWeek": NotRequired[Literal[0, 2, 1, 3, 4, 5, 6]],
            "weekdayFormat": NotRequired[str],
            "weekendDays": NotRequired[typing.Sequence[Literal[0, 2, 1, 3, 4, 5, 6]]],
            "withWeekendDays": NotRequired[bool],
            "consistentWeeks": NotRequired[bool],
            "highlightToday": NotRequired[bool],
            "radius": NotRequired[str],
            "withOutsideDays": NotRequired[bool],
            "labels": NotRequired["MobileMonthViewPropsLabels"],
            "mode": NotRequired[Literal["default", "static"]],
            "eventsHeaderFormat": NotRequired[str],
            "recurrenceExpansionLimit": NotRequired[NumberType],
            "eventTimeFormat": NotRequired[str]
        }
    )

    LoadingState = TypedDict(
        "LoadingState",
            {
            "is_loading": bool,
            "prop_name": str,
            "component_name": str
        }
    )


    def __init__(
        self,
        events: typing.Optional[typing.Sequence[typing.Any]] = None,
        date: typing.Optional[str] = None,
        view: typing.Optional[Literal["day", "week", "month", "year"]] = None,
        eventClickData: typing.Optional[typing.Any] = None,
        dayViewProps: typing.Optional["DayViewProps"] = None,
        weekViewProps: typing.Optional["WeekViewProps"] = None,
        monthViewProps: typing.Optional["MonthViewProps"] = None,
        yearViewProps: typing.Optional["YearViewProps"] = None,
        withAgenda: typing.Optional[bool] = None,
        locale: typing.Optional[str] = None,
        labels: typing.Optional["Labels"] = None,
        layout: typing.Optional[Literal["default", "responsive"]] = None,
        mobileMonthViewProps: typing.Optional["MobileMonthViewProps"] = None,
        radius: typing.Optional[typing.Union[str, NumberType]] = None,
        recurrenceExpansionLimit: typing.Optional[NumberType] = None,
        hiddenFrom: typing.Optional[str] = None,
        visibleFrom: typing.Optional[str] = None,
        mod: typing.Optional[typing.Union[str, dict, typing.Sequence[typing.Union[str, dict]]]] = None,
        m: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        my: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        mx: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        mt: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        mb: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        ms: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        me: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        ml: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        mr: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        p: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        py: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        px: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        pt: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        pb: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        ps: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        pe: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        pl: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        pr: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bd: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bdrs: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bg: typing.Optional[typing.Union[str, dict]] = None,
        c: typing.Optional[typing.Union[str, dict]] = None,
        opacity: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        ff: typing.Optional[typing.Union[str, dict]] = None,
        fz: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        fw: typing.Optional[typing.Union[NumberType, dict, Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["bold"], Literal["normal"], Literal["bolder"], Literal["lighter"]]] = None,
        lts: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        ta: typing.Optional[typing.Union[dict, Literal["left"], Literal["right"], Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["-webkit-match-parent"], Literal["center"], Literal["end"], Literal["justify"], Literal["match-parent"], Literal["start"]]] = None,
        lh: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        fs: typing.Optional[typing.Union[dict, Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["normal"], Literal["italic"], Literal["oblique"]]] = None,
        tt: typing.Optional[typing.Union[dict, Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["none"], Literal["capitalize"], Literal["full-size-kana"], Literal["full-width"], Literal["lowercase"], Literal["uppercase"]]] = None,
        td: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        w: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        miw: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        maw: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        h: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        mih: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        mah: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bgsz: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bgp: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bgr: typing.Optional[typing.Union[dict, Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["no-repeat"], Literal["repeat"], Literal["repeat-x"], Literal["repeat-y"], Literal["round"], Literal["space"]]] = None,
        bga: typing.Optional[typing.Union[dict, Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["fixed"], Literal["local"], Literal["scroll"]]] = None,
        pos: typing.Optional[typing.Union[dict, Literal["static"], Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["fixed"], Literal["-webkit-sticky"], Literal["absolute"], Literal["relative"], Literal["sticky"]]] = None,
        top: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        left: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        bottom: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        right: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        inset: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        display: typing.Optional[typing.Union[dict, Literal["flex"], Literal["-moz-initial"], Literal["inherit"], Literal["initial"], Literal["revert"], Literal["revert-layer"], Literal["unset"], Literal["none"], Literal["block"], Literal["inline"], Literal["run-in"], Literal["-ms-flexbox"], Literal["-ms-grid"], Literal["-webkit-flex"], Literal["flow"], Literal["flow-root"], Literal["grid"], Literal["ruby"], Literal["table"], Literal["ruby-base"], Literal["ruby-base-container"], Literal["ruby-text"], Literal["ruby-text-container"], Literal["table-caption"], Literal["table-cell"], Literal["table-column"], Literal["table-column-group"], Literal["table-footer-group"], Literal["table-header-group"], Literal["table-row"], Literal["table-row-group"], Literal["-ms-inline-flexbox"], Literal["-ms-inline-grid"], Literal["-webkit-inline-flex"], Literal["inline-block"], Literal["inline-flex"], Literal["inline-grid"], Literal["inline-list-item"], Literal["inline-table"], Literal["contents"], Literal["list-item"]]] = None,
        flex: typing.Optional[typing.Union[str, NumberType, dict]] = None,
        className: typing.Optional[str] = None,
        style: typing.Optional[typing.Any] = None,
        lightHidden: typing.Optional[bool] = None,
        darkHidden: typing.Optional[bool] = None,
        mis: typing.Optional[typing.Union[NumberType, Literal["xs"], Literal["sm"], Literal["md"], Literal["lg"], Literal["xl"]]] = None,
        mie: typing.Optional[typing.Union[NumberType, Literal["xs"], Literal["sm"], Literal["md"], Literal["lg"], Literal["xl"]]] = None,
        pis: typing.Optional[typing.Union[NumberType, Literal["xs"], Literal["sm"], Literal["md"], Literal["lg"], Literal["xl"]]] = None,
        pie: typing.Optional[typing.Union[NumberType, Literal["xs"], Literal["sm"], Literal["md"], Literal["lg"], Literal["xl"]]] = None,
        classNames: typing.Optional[dict] = None,
        styles: typing.Optional[typing.Any] = None,
        unstyled: typing.Optional[bool] = None,
        variant: typing.Optional[str] = None,
        attributes: typing.Optional[typing.Any] = None,
        id: typing.Optional[typing.Union[str, dict]] = None,
        tabIndex: typing.Optional[NumberType] = None,
        loading_state: typing.Optional["LoadingState"] = None,
        **kwargs
    ):
        self._prop_names = ['id', 'aria-*', 'attributes', 'bd', 'bdrs', 'bg', 'bga', 'bgp', 'bgr', 'bgsz', 'bottom', 'c', 'className', 'classNames', 'darkHidden', 'data-*', 'date', 'dayViewProps', 'display', 'eventClickData', 'events', 'ff', 'flex', 'fs', 'fw', 'fz', 'h', 'hiddenFrom', 'inset', 'labels', 'layout', 'left', 'lh', 'lightHidden', 'loading_state', 'locale', 'lts', 'm', 'mah', 'maw', 'mb', 'me', 'mie', 'mih', 'mis', 'miw', 'ml', 'mobileMonthViewProps', 'mod', 'monthViewProps', 'mr', 'ms', 'mt', 'mx', 'my', 'opacity', 'p', 'pb', 'pe', 'pie', 'pis', 'pl', 'pos', 'pr', 'ps', 'pt', 'px', 'py', 'radius', 'recurrenceExpansionLimit', 'right', 'style', 'styles', 'ta', 'tabIndex', 'td', 'top', 'tt', 'unstyled', 'variant', 'view', 'visibleFrom', 'w', 'weekViewProps', 'withAgenda', 'yearViewProps']
        self._valid_wildcard_attributes =            ['data-', 'aria-']
        self.available_properties = ['id', 'aria-*', 'attributes', 'bd', 'bdrs', 'bg', 'bga', 'bgp', 'bgr', 'bgsz', 'bottom', 'c', 'className', 'classNames', 'darkHidden', 'data-*', 'date', 'dayViewProps', 'display', 'eventClickData', 'events', 'ff', 'flex', 'fs', 'fw', 'fz', 'h', 'hiddenFrom', 'inset', 'labels', 'layout', 'left', 'lh', 'lightHidden', 'loading_state', 'locale', 'lts', 'm', 'mah', 'maw', 'mb', 'me', 'mie', 'mih', 'mis', 'miw', 'ml', 'mobileMonthViewProps', 'mod', 'monthViewProps', 'mr', 'ms', 'mt', 'mx', 'my', 'opacity', 'p', 'pb', 'pe', 'pie', 'pis', 'pl', 'pos', 'pr', 'ps', 'pt', 'px', 'py', 'radius', 'recurrenceExpansionLimit', 'right', 'style', 'styles', 'ta', 'tabIndex', 'td', 'top', 'tt', 'unstyled', 'variant', 'view', 'visibleFrom', 'w', 'weekViewProps', 'withAgenda', 'yearViewProps']
        self.available_wildcard_properties =            ['data-', 'aria-']
        _explicit_args = kwargs.pop('_explicit_args')
        _locals = locals()
        _locals.update(kwargs)  # For wildcard attrs and excess named props
        args = {k: _locals[k] for k in _explicit_args}

        super(Schedule, self).__init__(**args)

setattr(Schedule, "__init__", _explicitize_args(Schedule.__init__))
