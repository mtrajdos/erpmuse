"""Main application entry point"""
import argparse
import os
import sys

# Parse arguments before importing Kivy, which otherwise rejects unknown options
os.environ["KIVY_NO_ARGS"] = "1"
parser = argparse.ArgumentParser(description="ERP experiment for the Muse EEG headset")
parser.add_argument(
    "--simulate",
    action="store_true",
    help="stream simulated Mind Monitor EEG data, so no headset is needed"
)
args = parser.parse_args(sys.argv[1:] if __name__ == "__main__" else [])

from kivy.config import Config
from kivy.core.window import Window
from kivy.app import App
from kivy.logger import Logger
from kivy.utils import platform as kivy_platform

# Import modules
from erpmuse.config import Config as AppConfig
from erpmuse.experiment_logger import ExperimentLogger
from erpmuse.experiment_flow_controller import ExperimentFlowController
from erpmuse.experiment_param_controller import ExperimentParamController
from erpmuse.ui_controller import UIController
from erpmuse.connection_monitor import ConnectionMonitor
from erpmuse.osc_receiver import osc_receiver

# Window configuration (must be before other imports)
Window.borderless = True
Config.set('graphics', 'fullscreen', 'auto')
Config.set('graphics', 'vsync', '1')
Config.set('graphics', 'maxfps', '0')
Config.write()

class EmoScenes(App):
    def __init__(self, simulate_eeg=False, **kwargs):
        super().__init__(**kwargs)
        
        # Initialize configuration
        self.config = AppConfig()
        
        # Initialize controllers
        self.param_controller = ExperimentParamController()
        self.logger = ExperimentLogger(self.config)
        self.ui_controller = UIController(self.config, self.param_controller)
        self.connection_monitor = ConnectionMonitor(osc_receiver, self.config)
        
        # Initialize flow controller with dependencies
        self.flow_controller = ExperimentFlowController(
            self.config,
            self.ui_controller,
            self.logger,
            self.connection_monitor
        )
        
        # Setup platform specifics
        self._setup_platform()
        
        # Setup callbacks
        self._setup_callbacks()
        
        # Start OSC receiver
        osc_receiver.start()
        
        # Optionally replace the headset with a simulated stream
        self.eeg_simulator = None
        if simulate_eeg:
            from erpmuse.eeg_simulator import EEGSimulator
            self.eeg_simulator = EEGSimulator(osc_receiver.ip, osc_receiver.port)
            self.eeg_simulator.start()
            Logger.info("Streaming simulated EEG data")
        
    def _setup_platform(self):
        """Configure platform-specific settings"""
        if self.config.IS_MOBILE and kivy_platform == 'android':
            try:
                from jnius import autoclass
                Process = autoclass('android.os.Process')
                Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_DISPLAY)
                Logger.info("Set Android thread priority to URGENT_DISPLAY")
            except Exception as e:
                Logger.warning(f"Could not set Android priority: {e}")
    
    def _setup_callbacks(self):
        """Setup inter-module callbacks"""
        # Connection monitor callbacks
        self.connection_monitor.set_callbacks(
            on_lost=self.flow_controller.pause_experiment,
            on_restored=self.flow_controller.resume_experiment
        )
        
        # Flow controller callbacks
        self.flow_controller.on_experiment_end = self.end_experiment
        
        # UI touch handler
        self.ui_controller.set_touch_handler(self.flow_controller.handle_touch)
    
    def build(self):
        """Build the app UI"""
        return self.ui_controller.layout
    
    def on_start(self):
        """Called when app starts"""
        Window.fullscreen = "auto"
        
        # Initialize experiment parameters
        experiment_params = self.param_controller.get_experiment_params()
        
        # Initialize flow controller
        self.flow_controller.initialize(self.param_controller)
        
        # Initialize logger once the images are counted, as its header includes the total
        experiment_params['total_images'] = len(self.flow_controller.preloaded_images)
        self.logger.initialize(experiment_params)
        
        # Show instructions
        self.ui_controller.show_instructions()
        
        Logger.info("Application started")
    
    def end_experiment(self):
        """Clean up and end the experiment"""
        Logger.info("Ending experiment")
        
        # Stop monitoring
        self.connection_monitor.stop_monitoring()
        
        # Stop simulated stream and OSC receiver
        if self.eeg_simulator:
            self.eeg_simulator.stop()
        osc_receiver.stop()
        
        # Close logger
        self.logger.close()
        
        # Exit app
        self.stop()

if __name__ == "__main__":
    try:
        EmoScenes(simulate_eeg=args.simulate).run()
    except Exception as e:
        Logger.error(f'Application Error: {str(e)}')