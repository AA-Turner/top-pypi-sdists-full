import objc
from Cocoa import (  # NSBezelStylePush,
    NSActionCell,
    NSApp,
    NSApplication,
    NSBackingStoreBuffered,
    NSBeep,
    NSBezelStyleCircular,
    NSBezierPath,
    NSButton,
    NSButtonTypeRadio,
    NSButtonTypeSwitch,
    NSColor,
    NSColorWell,
    NSComboBox,
    NSControl,
    NSControlStateValueOn,
    NSDatePicker,
    NSFont,
    NSLevelIndicator,
    NSLevelIndicatorStyleContinuousCapacity,
    NSMakeRange,
    NSMakeRect,
    NSMenu,
    NSMenuItem,
    NSObject,
    NSPopUpButton,
    NSProgressIndicator,
    NSProgressIndicatorStyleBar,
    NSRect,
    NSRectFill,
    NSScrollView,
    NSSearchField,
    NSSegmentedControl,
    NSSlider,
    NSStepper,
    NSString,
    NSTableColumn,
    NSTableHeaderCell,
    NSTableView,
    NSTableViewSolidHorizontalGridLineMask,
    NSTableViewSolidVerticalGridLineMask,
    NSTabView,
    NSTabViewController,
    NSTabViewItem,
    NSTextAlignmentCenter,
    NSTextField,
    NSTextView,
    NSView,
    NSWindow,
    NSWindowStyleMaskClosable,
    NSWindowStyleMaskMiniaturizable,
    NSWindowStyleMaskResizable,
    NSWindowStyleMaskTitled,
)
from objc import super

_wndW = 600
_wndH = 600

sliderValueFld = NSTextField


class Tab1View(NSView):
    def initWithFrame_(self, frame):
        super().initWithFrame_(frame)
        return self

    def drawRect_(self, rect):
        NSColor.redColor().set()
        NSRectFill(self.bounds())


class Tab2View(NSView):
    def initWithFrame_(self, frame):
        super().initWithFrame_(frame)
        return self

    def drawRect_(self, rect):
        NSColor.lightGrayColor().set()
        NSRectFill(self.bounds())


class Tab3View(NSView):
    def initWithFrame_(self, frame):
        super().initWithFrame_(frame)
        return self

    def drawRect_(self, rect):
        NSColor.blueColor().set()
        NSRectFill(self.bounds())


class DotView(NSView):

    dotRect = NSRect
    myColor = NSColor
    radius = float

    def initWithFrame_(self, frame):
        super().initWithFrame_(frame)
        self.radius = 25
        self.myColor = NSColor.orangeColor()
        return self

    def changeRadius_(self, sender):
        self.radius = sender.value()
        self.setNeedsDisplay_(True)

    def changeColor_(self, sender):
        self.myColor = sender.color()
        self.setNeedsDisplay_(True)

    def drawRect_(self, rect):
        NSColor.whiteColor().set()
        NSRectFill(self.bounds())
        dotRect = NSMakeRect(
            self.bounds().size.width / 2 - self.radius,
            self.bounds().size.height / 2 - self.radius,
            self.radius * 2,
            self.radius * 2,
        )
        self.myColor.set()
        NSBezierPath.bezierPathWithOvalInRect_(dotRect).fill()


NSTabViewDelegate = objc.protocolNamed("NSTabViewDelegate")


class AppDelegate(NSObject, protocols=[NSTabViewDelegate]):

    def tabView_didSelectTabViewItem_(self, tabView, tabViewItem):
        print("Selected = ", tabViewItem)
        print("identifier = ", tabViewItem.identifier())
        if tabViewItem.identifier() == ("Tab 2"):
            print("You selected Tab 2.")

    def myBtnAction_(self, sender):
        print("Hello World!")
        NSBeep()

    def radioBtnAction_(self, sender):
        print("tag = ", sender.tag())
        print("title = ", sender.title())

    def buildMenu(self):
        menubar = NSMenu.alloc().init()
        app_menu_item = NSMenuItem.alloc().init()
        menubar.addItem_(app_menu_item)
        NSApp.setMainMenu_(menubar)
        app_menu = NSMenu.alloc().init()
        quit_menu_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit", "terminate:", "q"
        )
        app_menu.addItem_(quit_menu_item)
        app_menu_item.setSubmenu_(app_menu)

    def buildWnd(self):
        frame = NSMakeRect(0, 0, _wndW, _wndH)
        wndStyle = (
            NSWindowStyleMaskTitled
            | NSWindowStyleMaskClosable
            | NSWindowStyleMaskMiniaturizable
            | NSWindowStyleMaskResizable
        )
        self.wnd = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame, wndStyle, NSBackingStoreBuffered, False
        )
        self.wnd.setTitle_("Controls Demo")
        self.wnd.center()
        self.wnd.orderFrontRegardless()

        dotView = DotView.alloc().initWithFrame_(NSMakeRect(420, _wndH - 160, 150, 150))
        self.wnd.contentView().addSubview_(dotView)

        slider = NSSlider.sliderWithValue_minValue_maxValue_target_action_(
            25, 0.0, 60, dotView, "changeRadius:"
        )
        slider.setFrame_(NSMakeRect(180, _wndH - 100, 150, 30))
        self.wnd.contentView().addSubview_(slider)

        # Text Field as Label
        label = NSTextField.alloc().initWithFrame_(NSMakeRect(30, _wndH - 45, 210, 30))
        self.wnd.contentView().addSubview_(label)
        label.setBackgroundColor_(NSColor.clearColor())
        label.setSelectable_(False)
        label.setBordered_(False)
        label.setFont_(NSFont.fontWithName_size_("Lucida Grande", 20.0))
        label.setStringValue_("Welcome to PyObjc!")

        # TextField - editable
        txtFld = NSTextField.alloc().initWithFrame_(
            NSMakeRect(240, _wndH - 40, 150, 24)
        )
        self.wnd.contentView().addSubview_(txtFld)
        txtFld.setStringValue_("Name:")

        # Push button
        # myBtn = NSButton.alloc().initWithFrame_(NSMakeRect(30, _wndH - 100, 70, 30))
        # self.wnd.contentView().addSubview_(myBtn)
        # myBtn.setBezelStyle_(NSBezelStylePush)
        # myBtn.setTitle_("Beep")
        # myBtn.setAction_("myBtnAction:")

        # Stepper
        stepper = NSStepper.alloc().initWithFrame_(NSMakeRect(100, _wndH - 100, 24, 30))
        self.wnd.contentView().addSubview_(stepper)
        stepper.setContinuous_(True)
        stepper.setAutorepeat_(True)
        stepper.setValueWraps_(False)
        stepper.setMinValue_(0)
        stepper.setMaxValue_(100)
        stepper.setIntValue_(60)

        #  StepperValueFld
        stepperValueFld = NSTextField.alloc().initWithFrame_(
            NSMakeRect(125, _wndH - 98, 40, 24)
        )
        self.wnd.contentView().addSubview_(stepperValueFld)
        stepperValueFld.setSelectable_(False)
        stepperValueFld.setAlignment_(NSTextAlignmentCenter)
        stepperValueFld.takeStringValueFrom_(stepper)

        stepper.setTarget_(stepperValueFld)
        stepper.setAction_("takeIntValueFrom:")

        # ColorWell
        colorWell = NSColorWell.alloc().initWithFrame_(
            NSMakeRect(340, _wndH - 100, 50, 30)
        )
        self.wnd.contentView().addSubview_(colorWell)
        colorWell.setColor_(NSColor.orangeColor())
        colorWell.setTarget_(dotView)
        colorWell.setAction_("changeColor:")

        # ComboBox
        combo = NSComboBox.alloc().initWithFrame_(NSMakeRect(30, _wndH - 150, 120, 24))
        self.wnd.contentView().addSubview_(combo)
        fruit = ["Apples", "Oranges", "Peaches"]
        combo.addItemsWithObjectValues_(fruit)
        combo.setStringValue_("NSComboBox")

        # Popup Menu
        pup = NSPopUpButton.alloc().initWithFrame_(NSMakeRect(160, _wndH - 150, 80, 24))
        self.wnd.contentView().addSubview_(pup)
        pup.insertItemWithTitle_atIndex_("Item 1", 0)
        pup.insertItemWithTitle_atIndex_("Item 2", 1)
        pup.insertItemWithTitle_atIndex_("Item 3", 2)

        # Switch button
        switchBtn = NSButton.alloc().initWithFrame_(
            NSMakeRect(250, _wndH - 150, 210, 24)
        )
        self.wnd.contentView().addSubview_(switchBtn)
        switchBtn.setButtonType_(NSButtonTypeSwitch)
        switchBtn.setTitle_("NSButtonTypeSwitch")
        switchBtn.setState_(NSControlStateValueOn)

        # DatePicker
        datePicker = NSDatePicker.alloc().initWithFrame_(
            NSMakeRect(30, _wndH - 200, 200, 24)
        )
        self.wnd.contentView().addSubview_(datePicker)

        # Progress Indicator
        progress = NSProgressIndicator.alloc().initWithFrame_(
            NSMakeRect(240, _wndH - 200, 120, 20)
        )
        progress.setStyle_(NSProgressIndicatorStyleBar)
        progress.setMinValue_(0.0)
        progress.setMaxValue_(100.0)
        progress.incrementBy_(1.0)
        progress.startAnimation_(self)
        self.wnd.contentView().addSubview_(progress)

        # Level Indicator
        level = NSLevelIndicator.alloc().initWithFrame_(
            NSMakeRect(370, _wndH - 200, 200, 20)
        )
        level.setLevelIndicatorStyle_(NSLevelIndicatorStyleContinuousCapacity)
        level.setMinValue_(0)
        level.setMaxValue_(12)
        level.setIntValue_(6)
        self.wnd.contentView().addSubview_(level)

        # Segmented Control
        seg = NSSegmentedControl.alloc().initWithFrame_(
            NSMakeRect(30, _wndH - 250, 120, 24)
        )
        self.wnd.contentView().addSubview_(seg)
        seg.setSegmentCount_(2)
        seg.setLabel_forSegment_("First", 0)
        seg.setLabel_forSegment_("Second", 1)

        # Search Field
        searchFld = NSSearchField.alloc().initWithFrame_(
            NSMakeRect(160, _wndH - 250, 160, 24)
        )
        self.wnd.contentView().addSubview_(searchFld)

        # Radio Group
        os = ["Windows", "MacOS", "Linux"]
        btn = NSButton
        _btnW = 75
        _btnH = 24
        _hgap = 15
        _left = 335
        _top = _wndH - 250
        for i in range(0, 3, 1):
            frameRect = NSMakeRect(_left + (_hgap + _btnW) * i, _top, _btnW, _btnH)
            btn = NSButton.alloc().initWithFrame_(frameRect)
            btn.setButtonType_(NSButtonTypeRadio)
            btn.setTag_(i)
            btn.setTitle_(os[i])
            btn.setAction_("radioBtnAction:")
            self.wnd.contentView().addSubview_(btn)
            if i == 0:
                btn.setState_(NSControlStateValueOn)

        tab1View = Tab1View.alloc().initWithFrame_(NSMakeRect(0, 0, 250, 140))
        tab2View = Tab2View.alloc().initWithFrame_(NSMakeRect(0, 0, 250, 140))
        tab3View = Tab3View.alloc().initWithFrame_(NSMakeRect(0, 0, 250, 140))

        # TabView
        tab = NSTabView.alloc().initWithFrame_(NSMakeRect(330, _wndH - 410, 250, 140))

        item1 = NSTabViewItem.alloc().initWithIdentifier_("Tab 1")
        item1.setLabel_("One")
        item1.setView_(tab1View)
        tab.addTabViewItem_(item1)

        item2 = NSTabViewItem.alloc().initWithIdentifier_("Tab 2")
        item2.setLabel_("Two")
        tab.addTabViewItem_(item2)
        myBtn = NSButton.alloc().initWithFrame_(NSMakeRect(20, 20, 100, 24))
        myBtn.setTitle_("My Btn")
        item2.setView_(tab2View)
        tab2View.addSubview_(myBtn)
        myBtn.setAction_("myBtnAction:")
        item2.setColor_(NSColor.redColor())

        item3 = NSTabViewItem.alloc().initWithIdentifier_("Tab 3")
        item3.setView_(tab3View)
        item3.setLabel_("Three")
        tab.addTabViewItem_(item3)

        self.wnd.contentView().addSubview_(tab)
        tab.setDelegate_(self)

        #  Table View with Scroll
        scrollView = NSScrollView.alloc().initWithFrame_(
            NSMakeRect(20, _wndH - 400, 300, 120)
        )
        tableView = NSTableView.alloc().initWithFrame_(NSMakeRect(0, 0, 300, 120))
        tableView.setRowHeight_(22)
        tableView.setGridStyleMask_(
            NSTableViewSolidHorizontalGridLineMask
            | NSTableViewSolidVerticalGridLineMask
        )
        tableView.setAllowsColumnSelection_(True)
        colOne = NSTableColumn.alloc().initWithIdentifier_("col1")
        colOne.setWidth_(100)
        colOne.headerCell().setStringValue_("Col 1")
        tableView.addTableColumn_(colOne)
        colTwo = NSTableColumn.alloc().initWithIdentifier_("col2")
        colTwo.headerCell().setStringValue_("Col 2")
        tableView.addTableColumn_(colTwo)
        colThree = NSTableColumn.alloc().initWithIdentifier_("col3")
        colThree.headerCell().setStringValue_("Col 3")
        tableView.addTableColumn_(colThree)
        scrollView.setDocumentView_(tableView)
        scrollView.setHasVerticalScroller_(True)
        self.wnd.contentView().addSubview_(scrollView)

        #  TextView with Scroll
        scrlView = NSScrollView.alloc().initWithFrame_(
            NSMakeRect(20, _wndH - 550, _wndW - 40, 120)
        )
        scrlView.setHasVerticalScroller_(True)
        txtView = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, _wndW - 40, 120))
        scrlView.setDocumentView_(txtView)
        txtView.insertText_replacementRange_(
            "Enter text - Right click for menu.", NSMakeRange(0, 0)
        )
        self.wnd.contentView().addSubview_(scrlView)

        # Quit Button
        quitBtn = NSButton.alloc().initWithFrame_(NSMakeRect(_wndW - 60, 10, 50, 30))
        self.wnd.contentView().addSubview_(quitBtn)
        quitBtn.setBezelStyle_(NSBezelStyleCircular)
        quitBtn.setTitle_("Q")
        quitBtn.setAction_("terminate:")

    def applicationDidFinishLaunching_(self, aNotification):
        self.buildMenu()
        self.buildWnd()

    def applicationShouldTerminateAfterLastWindowClosed_(self, sender):
        return True


def main():
    app = NSApplication.sharedApplication()
    delegate = AppDelegate.alloc().init()
    app.setDelegate_(delegate)
    app.run()


main()
