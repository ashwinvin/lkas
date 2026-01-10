import logging
import queue
import carla

from lane_detect import Detector


class CarlaSim:
    def __init__(
        self,
        host: str,
        collect_data: bool,
        cam_size: tuple[str, str],
        spec_offset: tuple[int, int, int],
        detector: Detector,
    ):
        self._cam_size = cam_size
        self._collect_data = collect_data
        self._spec_offset = spec_offset

        self.detector = detector

        self.client = carla.Client(host)
        self.world = self.client.get_world()
        self.img_queue = queue.Queue()

        self.setup_world()

        if self._collect_data:
            self.ego_vehicle.set_autopilot(True)


    def setup_world(self):
        vehicle_bp = self.world.get_blueprint_library().find(
            "vehicle.jeep.wrangler_rubicon"
        )
        # vehicle_bp.set_attribute("role_name", "sim_car")

        self.ego_vehicle = self.world.try_spawn_actor(
            vehicle_bp,
            self.world.get_map().get_spawn_points()[1],
        )

        logging.info(self.ego_vehicle)
        if not self.ego_vehicle:
            logging.exception("Failed to spawn vehicle")
            raise Exception

        self.world.wait_for_tick()
        logging.info(f"Vehicle spawned. ID:{self.ego_vehicle.id}")

        spectator = self.world.get_spectator()
        spectator.set_transform(self.ego_vehicle.get_transform())

        camera_pos = carla.Transform(carla.Location(x=2.1, z=3.5))
        camera_bp = self.world.get_blueprint_library().find("sensor.camera.rgb")
        camera_bp.set_attribute("image_size_x", self._cam_size[0])
        camera_bp.set_attribute("image_size_y", self._cam_size[1])

        self.camera: carla.Sensor = self.world.spawn_actor(  # type: ignore
            camera_bp,
            camera_pos,
            attach_to=self.ego_vehicle,
        )

        settings = self.world.get_settings()
        logging.info(f"Server delta secs: {settings.fixed_delta_seconds}")
        # settings.fixed_delta_seconds = 0.1  # fps: 10
        settings.synchronous_mode = True  # sim will progress only after client tick

        self.world.apply_settings(settings)
        logging.info("World initialised")
        self.camera.listen(self.img_queue.put)

    def spectator_follow_car(self):
        vehicle_transform = self.ego_vehicle.get_transform()
        car_forward_vec = vehicle_transform.get_forward_vector()

        offset = carla.Location(
            x=-self._spec_offset[0] * car_forward_vec.x,
            y=-self._spec_offset[1] * car_forward_vec.y,
            z=self._spec_offset[2],
        )

        location = vehicle_transform.location + offset
        rotation = carla.Rotation(pitch=-20.0, yaw=vehicle_transform.rotation.yaw)

        spec_transform = carla.Transform(location, rotation)

        spectator = self.world.get_spectator()
        spectator.set_transform(spec_transform)
        logging.debug(
            f"Vehicle cur pos: {vehicle_transform.location} \n Spec cur pos: {spectator.get_transform().location}"
        )

    def run(self):
        try:
            i = 0
            while True:
                if i > 30:
                    raise StopIteration
                i += 1
                self.world.tick()
                self.spectator_follow_car()

                img = self.img_queue.get()
                img.save_to_disk(f"data/{i}.png")
                # self.detector.process(img.raw_bytes, img.height, img.width)

        except KeyboardInterrupt:
            logging.info("Keyboard interrupt recieved. Stopping")

        except Exception as e:
            logging.error(f"Exception Occurred: {e}")
            import traceback

            traceback.print_exc()

        finally:
            if self.camera.is_alive:
                self.camera.destroy()
                logging.info("Destroyed Camera")

            if self.ego_vehicle.is_alive:
                self.ego_vehicle.destroy()
                logging.info("Destroyed vehicle")

        logging.info("Exiting simulation")
