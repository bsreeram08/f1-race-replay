import arcade
import arcade.gui
import threading
import sys
from src.f1_data import get_available_years, get_event_list
from src.ui_components import GlassPanel

class LauncherView(arcade.View):
    def __init__(self):
        super().__init__()
        self.manager = arcade.gui.UIManager()
        
        self.state = "YEAR" # YEAR, EVENT, SESSION
        self.selected_year = None
        self.selected_event = None
        self.selected_session = None
        
        self.years = get_available_years()
        self.events = []
        self.loading = False
        self.error_message = None
        
        # UI Elements
        self.v_box = arcade.gui.UIBoxLayout()
        self.setup_ui()

    def on_show_view(self):
        self.manager.enable()
        arcade.set_background_color(arcade.color.BLACK)

    def on_hide_view(self):
        self.manager.disable()

    def setup_ui(self):
        self.manager.clear()
        self.v_box.clear()

        if self.state == "YEAR":
            self.setup_year_ui()
        elif self.state == "EVENT":
            self.setup_event_ui()
        elif self.state == "SESSION":
            self.setup_session_ui()

    def setup_year_ui(self):
        # Using label instead of text widget if possible, or just plain text
        title = arcade.gui.UILabel(text="F1 RACE REPLAY", width=400, height=50, font_size=32, font_name="Kenney Future", text_color=arcade.color.RED_DEVIL, align="center")
        self.v_box.add(title)
        
        subtitle = arcade.gui.UILabel(text="SELECT SEASON", width=400, height=30, font_size=16, text_color=arcade.color.LIGHT_GRAY, align="center")
        self.v_box.add(subtitle)

        # Space
        self.v_box.add(arcade.gui.UIDummy(width=400, height=20))

        grid = arcade.gui.UIGridLayout(column_count=4, row_count=len(self.years)//4 + 1)
        for i, year in enumerate(reversed(self.years)):
            btn = arcade.gui.UIFlatButton(text=str(year), width=100, height=40)
            btn.on_click = self.make_year_click_handler(year)
            grid.add(btn, col_num=i%4, row_num=i//4)
        
        self.v_box.add(grid)
        self.add_box_to_manager()

    def setup_event_ui(self):
        title = arcade.gui.UILabel(text=f"{self.selected_year} SEASON", width=400, height=40, font_size=24, text_color=arcade.color.RED_DEVIL, align="center")
        self.v_box.add(title)

        if self.loading:
            self.v_box.add(arcade.gui.UILabel(text="FETCHING EVENTS...", width=400, height=30, text_color=arcade.color.GOLD, align="center"))
        elif self.error_message:
            self.v_box.add(arcade.gui.UILabel(text=f"ERROR: {self.error_message}", width=400, height=30, text_color=arcade.color.RED, align="center"))
            back_btn = arcade.gui.UIFlatButton(text="GO BACK", width=200)
            back_btn.on_click = lambda e: self.transition_to("YEAR")
            self.v_box.add(back_btn)
        else:
            # Create a list of events
            scroll_box = arcade.gui.UIBoxLayout()
            # Since arcade doesn't have a built-in scrollable box easily, we'll just show the last 10 rounds if it's too many
            # but usually it fits.
            display_events = self.events[-15:] # Show recent if many
            for round_num, event_name in display_events:
                btn = arcade.gui.UIFlatButton(text=f"RD {round_num}: {event_name}", width=450, height=35)
                btn.on_click = self.make_event_handler(round_num)
                scroll_box.add(btn)
            
            self.v_box.add(scroll_box)
            
            self.v_box.add(arcade.gui.UIDummy(width=400, height=10))
            back_btn = arcade.gui.UIFlatButton(text="BACK TO YEARS", width=200)
            back_btn.on_click = lambda e: self.transition_to("YEAR")
            self.v_box.add(back_btn)

        self.add_box_to_manager()

    def setup_session_ui(self):
        title = arcade.gui.UILabel(text="SELECT SESSION", width=400, height=40, font_size=24, text_color=arcade.color.RED_DEVIL, align="center")
        self.v_box.add(title)
        self.v_box.add(arcade.gui.UIDummy(width=400, height=20))

        sessions = [
            ("RACE REPLAY", "R"),
            ("QUALIFYING REPLAY", "Q"),
            ("SPRINT RACE", "S"),
            ("SPRINT QUALIFYING", "SQ")
        ]
        
        for name, code in sessions:
            btn = arcade.gui.UIFlatButton(text=name, width=350, height=50)
            btn.on_click = self.make_session_handler(code)
            self.v_box.add(btn)
            self.v_box.add(arcade.gui.UIDummy(width=400, height=10))

        back_btn = arcade.gui.UIFlatButton(text="BACK TO EVENTS", width=200)
        back_btn.on_click = lambda e: self.transition_to("EVENT")
        self.v_box.add(back_btn)

        self.add_box_to_manager()

    def add_box_to_manager(self):
        self.manager.add(
            arcade.gui.UIAnchorWidget(
                anchor_x="center_x",
                anchor_y="center_y",
                child=self.v_box)
        )

    def transition_to(self, state):
        self.state = state
        self.setup_ui()

    def make_year_click_handler(self, year):
        def handler(event):
            self.selected_year = year
            self.loading = True
            self.error_message = None
            self.transition_to("EVENT")
            threading.Thread(target=self.load_events_task, daemon=True).start()
        return handler

    def load_events_task(self):
        try:
            self.events = get_event_list(self.selected_year)
            self.loading = False
        except Exception as e:
            self.error_message = str(e)
            self.loading = False

    def make_event_handler(self, round_num):
        def handler(event):
            self.selected_event = round_num
            self.transition_to("SESSION")
        return handler

    def make_session_handler(self, code):
        def handler(event):
            self.selected_session = code
            self.window.result = (self.selected_year, self.selected_event, self.selected_session)
            self.window.close()
            # Force cleanup of the run loop
            arcade.exit()
        return handler

    def on_update(self, delta_time):
        # Refresh UI if loading finished
        if self.state == "EVENT" and not self.loading and not self.error_message and len(self.v_box.children) <= 3:
            self.setup_ui()

    def on_draw(self):
        self.clear()
        # Draw background gradient/panel
        arcade.draw_lrtb_rectangle_filled(0, self.window.width, self.window.height, 0, (10, 10, 20))
        arcade.draw_circle_filled(self.window.width, 0, 300, (255, 0,0, 10))
        
        box_width = 700
        box_height = 600
        GlassPanel.draw(self.window.width/2, self.window.height/2, box_width, box_height, color=(20, 20, 25, 200))
        
        self.manager.draw()

class LauncherWindow(arcade.Window):
    def __init__(self):
        super().__init__(900, 750, "F1 Race Replay - Launcher", resizable=False)
        self.center_window()
        self.result = (None, None, None)
        try:
            self.launch_view = LauncherView()
            self.show_view(self.launch_view)
        except Exception as e:
            print(f"Failed to initialize Launcher View: {e}")
            self.close()
            raise

def run_launcher():
    window = None
    try:
        window = LauncherWindow()
        arcade.run()
        return window.result
    except Exception as e:
        print(f"Launcher Error: {e}")
        if window:
            try:
                window.close()
            except:
                pass
        raise
    finally:
        # Give a moment for the window to actually close
        pass
