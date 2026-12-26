import XCTest

/// Real taps on a simulator, plus Apple's own accessibility audit.
final class TourTests: XCTestCase {
    private func open(_ arguments: String...) -> XCUIApplication {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = arguments
        app.launch()
        return app
    }
    private func shoot(_ name: String) {
        let picture = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        picture.name = name
        picture.lifetime = .keepAlways
        add(picture)
    }
    private func see(_ text: String, in app: XCUIApplication, _ seconds: TimeInterval = 5) { XCTAssertTrue(app.staticTexts[text].waitForExistence(timeout: seconds), text) }

    func testTheWholeTask() throws {
        let app = open()
        XCTAssertFalse(app.staticTexts["Start here"].exists)
        app.buttons["Help"].tap()
        see("Start here", in: app)
        see("1 of 4", in: app)
        XCTAssertFalse(app.buttons["Next"].exists)
        Thread.sleep(forTimeInterval: 0.6)
        shoot("1-start")
        app.buttons["Add a tool"].tap() // through the dim
        see("Name the tool", in: app)
        app.buttons["Save tool"].tap()
        see("Give the tool a name first.", in: app)
        XCTAssertTrue(app.staticTexts["Name the tool"].exists)
        app.textFields["Name"].tap()
        app.textFields["Name"].typeText("Saw\n")
        Thread.sleep(forTimeInterval: 0.8)
        shoot("2-form")
        app.buttons["Save tool"].tap()
        see("It is on the list", in: app)
        XCTAssertTrue(app.staticTexts["Saw"].isHittable) // the row just made, not the one that was first before
        Thread.sleep(forTimeInterval: 0.6)
        shoot("3-row")
        app.buttons["Next"].tap()
        see("Take the list with you", in: app)
        XCTAssertTrue(app.buttons["Export"].waitForExistence(timeout: 3))
        Thread.sleep(forTimeInterval: 0.8)
        XCTAssertTrue(app.buttons["Export"].isHittable)
        shoot("4-export")
        app.buttons["Done"].tap()
        XCTAssertFalse(app.staticTexts["Take the list with you"].waitForExistence(timeout: 1))
    }

    func testSkipNeverSaysSaved() {
        let app = open("-rtl", "-dark")
        app.buttons["Help"].tap()
        see("Start here", in: app)
        Thread.sleep(forTimeInterval: 0.6)
        shoot("5-rtl")
        app.buttons["Skip practice"].tap()
        see("Take the list with you", in: app, 6) // the form was never opened and nothing was saved
        see("2 of 2", in: app)
        app.buttons["Back"].tap()
        see("Start here", in: app)
        app.buttons["Exit guide"].tap()
        XCTAssertFalse(app.staticTexts["Start here"].waitForExistence(timeout: 1))
        XCTAssertTrue(app.buttons["Add a tool"].isHittable)
    }

    func testAnOldSaveDoesNotMoveANewGuide() {
        let app = open("-late")
        app.buttons["Help"].tap()
        app.buttons["Add a tool"].tap()
        see("Name the tool", in: app)
        app.textFields["Name"].tap()
        app.textFields["Name"].typeText("Saw\n")
        app.buttons["Save tool"].tap()
        app.buttons["Exit guide"].tap()
        app.buttons["Help"].tap()
        see("Start here", in: app)
        XCTAssertFalse(app.staticTexts["It is on the list"].waitForExistence(timeout: 4))
        XCTAssertTrue(app.staticTexts["Start here"].exists)
    }

    func testAccessibilityAuditOfTheCard() throws {
        let app = open()
        app.buttons["Help"].tap()
        see("Start here", in: app)
        Thread.sleep(forTimeInterval: 0.8)
        let ours = ["Start here", "Tap Add a tool.", "1 of 4", "Exit guide", "Skip practice"]
        try app.performAccessibilityAudit(for: [.contrast, .hitRegion, .sufficientElementDescription, .dynamicType, .textClipped, .trait]) { issue in
            !ours.contains(issue.element?.label ?? "") // the sample screen is not under test
        }
    }

    func testVeryLargeText() {
        let app = XCUIApplication()
        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXL"]
        app.launch()
        app.buttons["Help"].tap()
        see("Start here", in: app)
        Thread.sleep(forTimeInterval: 0.6)
        shoot("6-large-text")
        XCTAssertTrue(app.buttons["Exit guide"].isHittable)
        XCTAssertTrue(app.buttons["Skip practice"].isHittable)
        XCTAssertTrue(app.buttons["Add a tool"].isHittable)
    }
}
