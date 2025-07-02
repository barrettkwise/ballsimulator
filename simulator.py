import math
import os
import random
import sys
import time as Timer

from ball import BallObject
from file_handler import load_from_file as load
from file_handler import save_to_file as save
from vector import Vector2D
from view import Window


class Simulator:
    """
    A class to simulate the movement of balls in a window.

    Parameters
    ----------
    window_size: `tuple[int, int]`
        The size of the window as a tuple of (width, height).
    num_of_balls: `int`
        The number of balls to generate in the simulation. Default is a random integer between 2 and 100.
    load_from_file: `bool`
        If `True`, loads the balls from a file instead of generating them. Default is `False`.
    save_to_file: `bool`
        If `True`, saves the balls to a file after generating them. Default is `False`.
    time_step: `float`
        The time step for the simulation, which determines how often the balls are moved. Default is `0.01`.
    drawing_accuracy: `int`
        The number of decimal places to round the ball positions to when drawing them. Default is `0`.
    length_of_simulation: `float` or `None`
        The total length of the simulation in seconds. If `None`, the simulation runs indefinitely.
        Default is `None`.
    debug: `bool`
        If `True`, enables debug output to the console. Default is `False`.
    """

    @staticmethod
    def __closest_ball(
        pos: tuple[float, float], gen_balls: list[BallObject], search_dist: float
    ) -> BallObject | None:
        """
        Finds the closest ball to a given position.

        Parameters
        ----------
        pos
            The position to search for the closest ball.
        gen_balls
            A list of currently generated balls.
        search_dist
            The distance within which to search for the closest ball.

        Returns
        -------
        `BallObject` or `None`
            The closest ball to the given position, or `None` if no ball is found within the search distance.
        """

        if not isinstance(pos, tuple):
            raise TypeError("pos parameter must be a tuple.")
        if not isinstance(gen_balls, list):
            raise TypeError("gen_balls parameter must be a list.")
        if not isinstance(search_dist, (int, float)):
            raise TypeError("search_dist parameter must be an int or float.")

        nearby_balls = []
        # only add balls if they are within the search distance
        # gen balls = list of currently generated balls
        for b in gen_balls:
            if b.position == pos:
                continue
            # rough_dist = distance between the centers of the two balls
            rough_dist = math.sqrt(
                (
                    math.pow((b.position[0] - pos[0]), 2)
                    + math.pow((b.position[1] - pos[1]), 2)
                )
            )
            # only do further check on balls with a center to center distance
            # less than or equal to the search distance
            if rough_dist <= search_dist:
                points = (
                    [(b.position[0], b.position[1] + b.radius), False],
                    [(b.position[0], b.position[1] - b.radius), False],
                    [(b.position[0] - b.radius, b.position[1]), False],
                    [(b.position[0] + b.radius, b.position[1]), False],
                )
                distances = []
                for point in points:
                    cords = point[0]
                    dist = math.sqrt(
                        math.pow(cords[0] - pos[0], 2) + math.pow(cords[1] - pos[1], 2)
                    )
                    if dist <= search_dist:
                        point[1] = True
                        distances.append(dist)
                    else:
                        break

                # if all points are within the search distance, add the ball
                if all([point[1] for point in points]):
                    nearby_balls.append((b, min(distances)))

        len_nearby_balls = len(nearby_balls)
        if len_nearby_balls == 1:
            nearest_ball = nearby_balls[0][0]
            return nearest_ball

        elif len_nearby_balls > 1:
            nearby_balls.sort(key=lambda x: x[1])
            nearest_ball = nearby_balls[0][0]
            return nearest_ball

        else:
            return None

    @staticmethod
    def __detect_collision(
        ball1_position: tuple[float, float],
        ball1_radius: float,
        ball2: tuple[float, float],
        ball2_radius: float,
    ) -> bool:
        """
        Detects if two balls have collided.

        Parameters
        ----------
        ball1_position
            The position of the first ball as a tuple of (x, y) coordinates.
        ball1_radius
            The radius of the first ball.
        ball2
            The position of the second ball as a tuple of (x, y) coordinates.
        ball2_radius
            The radius of the second ball.

        Returns
        -------
        bool
            `True` if the two balls have collided, `False` otherwise.
        """

        if not isinstance(ball1_position, tuple):
            raise TypeError("ball1_position parameter must be a tuple.")
        if not isinstance(ball1_radius, (int, float)):
            raise TypeError("ball1_radius parameter must be an int or float.")
        if not isinstance(ball2, tuple):
            raise TypeError("ball2 parameter must be a tuple.")
        if not isinstance(ball2_radius, (int, float)):
            raise TypeError("ball2_radius parameter must be an int or float.")

        # Calculate the distance between the two balls
        distance = math.sqrt(
            (
                math.pow((ball2[0] - ball1_position[0]), 2)
                + math.pow((ball2[1] - ball1_position[1]), 2)
            )
        )

        # Calculate the sum of the two balls' radii
        radii_sum = ball1_radius + ball2_radius
        # Check if the distance is less than the sum of the radii
        return distance < radii_sum

    @staticmethod
    def __ball_to_ball_physics(ball1: BallObject, ball2: BallObject) -> Vector2D:
        """
        Determines the new velocity of a ball after a collision with another ball.

        Parameters
        ----------
        ball1
            The first ball involved in the collision.
        ball2
            The second ball involved in the collision.

        Returns
        -------
        Vector2D
            The new velocity of the first ball after the collision.

        Raises
        ------
        TypeError
            If either `ball1` or `ball2` is not an instance of `BallObject`.
        """

        if not isinstance(ball1, BallObject):
            raise TypeError("ball1 parameter must be a BallObject.")
        if not isinstance(ball2, BallObject):
            raise TypeError("ball2 parameter must be a BallObject.")

        def compute_velocity(
            v1: Vector2D, v2: Vector2D, m1: float, m2: float, x1: float, x2: float
        ) -> Vector2D:
            return v1 - (2 * m2 / (m1 + m2)) * (
                ((v1 - v2) * (x1 - x2)) / math.pow(x1 - x2, 2)
            ) * (x1 - x2)

        return compute_velocity(
            ball1.velocity,
            ball2.velocity,
            ball1.mass,
            ball2.mass,
            ball1.position[0],
            ball2.position[0],
        )

    @staticmethod
    def __get_quadrant(
        position: tuple[float, float] | None, ball: BallObject | None
    ) -> int | BallObject:
        """
        Find which quadrant the ball is in. If ball parameter is supplied, will update
        ball.quadrant attribute. If ball parameter is None, will return the quadrant as an int.

        Parameters
        ----------
        position
            The position of the ball as a tuple of (x, y) coordinates.
        ball
            The ball object to update the quadrant of. If `None`, will return the quadrant as
            an integer.

        Returns
        -------
        `int` or `BallObject`
            The quadrant of the ball as an integer (0-3) or the updated `BallObject` with the quadrant attribute set.
        """

        if not isinstance(position, tuple) and position is not None:
            raise TypeError("position parameter must be a tuple or None.")
        if not isinstance(ball, BallObject) and ball is not None:
            raise TypeError("ball parameter must be a BallObject or None.")

        if position is not None:
            position = round(position[0], 2), round(position[1], 2)
            # check if close to the axis
            if abs(position[0]) <= 10 or abs(position[1]) <= 10:
                return 4

            if position[0] > 0:
                if position[1] > 0:
                    return 0
                else:
                    return 3
            else:
                if position[1] > 0:
                    return 1
                else:
                    return 2

        elif ball is not None:
            # check if close to the axis
            if abs(ball.position[0]) <= 10 or abs(ball.position[1]) <= 10:
                ball.quadrant = 4
                return ball

            if ball.position[0] > 0:
                if ball.position[1] > 0:
                    ball.quadrant = 0
                    return ball
                else:
                    ball.quadrant = 3
                    return ball
            else:
                if ball.position[1] > 0:
                    ball.quadrant = 1
                    return ball
                else:
                    ball.quadrant = 2
                    return ball

        else:
            raise ValueError("position or ball parameter must be supplied.")

    def __init__(
        self,
        window_size: tuple[int, int],
        num_of_balls: int = random.randint(2, 100),
        load_from_file: bool = False,
        save_to_file: bool = False,
        time_step: float = 0.01,
        drawing_accuracy: int = 0,
        length_of_simulation: float | None = None,
        debug: bool = False,
    ) -> None:
        if not isinstance(window_size, tuple):
            raise TypeError("window_size parameter must be a tuple.")
        if not isinstance(num_of_balls, int):
            raise TypeError("num_of_balls parameter must be an integer.")
        if not isinstance(load_from_file, bool):
            raise TypeError("load_from_file parameter must be a boolean.")
        if not isinstance(save_to_file, bool):
            raise TypeError("save_to_file parameter must be a boolean.")
        if not isinstance(time_step, float):
            raise TypeError("time_step parameter must be a float.")
        if not isinstance(drawing_accuracy, int):
            raise TypeError("drawing_accuracy parameter must be an integer.")
        if not isinstance(length_of_simulation, (float, type(None))):
            raise TypeError("length_of_simulation parameter must be a float or None.")
        if not isinstance(debug, bool):
            raise TypeError("debug parameter must be a boolean.")

        self.window = Window(window_size[0], window_size[1], drawing_accuracy)
        self.num_of_balls = num_of_balls
        # dict of lists representing the quadrants of the window
        # each list contains the balls in that quadrant
        # the last list is for balls close to the axis
        self.balls = {0: [], 1: [], 2: [], 3: [], 4: []}
        self.time = 0.0
        self.time_step = time_step
        self.search_dist = max(self.window.width, self.window.height) / 2
        self.length_of_simulation = length_of_simulation
        self.pid = os.getpid()
        self.load_from_file = load_from_file
        self.save_to_file = save_to_file
        self.debug = debug

    def start(self) -> None:
        """Starts the simulation."""

        step_count = 0
        elapsed_time = 0.0
        self.window.draw_border()
        if self.load_from_file:
            # change to the file path where the balls are saved
            load_file = "balls.pkl"
            self.balls = load(load_file)
            if self.debug:
                print("Loaded balls from file.")
        else:
            self.__generate_balls()
            if self.save_to_file:
                # change to the file path where the balls will be saved
                save_file = "balls.pkl"
                save(self.balls, save_file)
            if self.debug:
                print("Ball generation complete.\nStarting simulation.")

        while True:
            begin_time = Timer.process_time()
            if self.length_of_simulation is not None:
                if Timer.process_time() >= self.length_of_simulation:
                    os.kill(self.pid, 9)
            num_of_balls = sum(len(self.balls[quadrant]) for quadrant in self.balls)
            ball_memory = sum(
                (
                    sys.getsizeof(ball)
                    for quadrant in self.balls
                    for ball in self.balls[quadrant]
                )
            )
            self.window.sim_info(step_count, elapsed_time, num_of_balls, ball_memory)
            self.window.draw_border()
            self.window.draw_axis()
            self.__draw_all_balls()
            self.window.screen.update()
            self.__move_balls()
            end_time = Timer.process_time()
            self.window.turtle.clear()
            self.time += self.time_step
            step_count += 1
            elapsed_time = end_time - begin_time
            if self.save_to_file:
                save(self.balls, save_file)

    def __move_balls(self) -> None:
        """Determines the new position of each ball."""

        # tuple of lists representing the quadrants of the window
        # each list contains the balls in that quadrant
        new_balls = {0: [], 1: [], 2: [], 3: [], 4: []}

        # list of tuples representing pairs of
        # balls that have collided
        collision_balls = []

        for q in self.balls:
            if self.debug:
                print(f"Current Quadrant: {q}")
            quadrant = self.balls[q]
            if len(quadrant) == 0:
                continue
            if len(quadrant) == 1:
                ball1_new_vel = self.__wall_collision(quadrant[0])
                ball1_new_x = quadrant[0].position[0] + (
                    ball1_new_vel.x * self.time_step
                )
                ball1_new_y = quadrant[0].position[1] + (
                    ball1_new_vel.y * self.time_step
                )
                new_pos = (ball1_new_x, ball1_new_y)
                new_quadrant = Simulator.__get_quadrant(new_pos, None)
                new_ball = BallObject(
                    new_pos,
                    ball1_new_vel,
                    quadrant[0].diameter,
                    new_quadrant,
                    quadrant[0].color,
                )
                new_balls[new_quadrant].append(new_ball)
                continue

            for ball in quadrant:
                if len(quadrant) == 2:
                    closest_ball = quadrant[1] if ball is quadrant[0] else quadrant[0]

                else:
                    closest_ball = Simulator.__closest_ball(
                        ball.position,
                        [b for b in quadrant if b is not ball],
                        self.search_dist,
                    )

                if closest_ball is None:
                    ball1_new_vel = self.__wall_collision(ball)
                    ball1_new_x = ball.position[0] + (ball1_new_vel.x * self.time_step)
                    ball1_new_y = ball.position[1] + (ball1_new_vel.y * self.time_step)
                    new_pos = (ball1_new_x, ball1_new_y)
                    new_quadrant = Simulator.__get_quadrant(new_pos, None)
                    new_ball = BallObject(
                        new_pos, ball1_new_vel, ball.diameter, new_quadrant, ball.color
                    )
                    new_balls[new_quadrant].append(new_ball)
                    continue

                if closest_ball is not None:
                    if self.__detect_collision(
                        ball.position,
                        ball.radius,
                        closest_ball.position,
                        closest_ball.radius,
                    ):
                        # Add the pair of balls to list of collided balls
                        collision_balls.append((ball, closest_ball))
                        continue

                    ball1_new_vel = self.__wall_collision(ball)
                    ball1_new_x = ball.position[0] + (ball1_new_vel.x * self.time_step)
                    ball1_new_y = ball.position[1] + (ball1_new_vel.y * self.time_step)
                    new_pos = (ball1_new_x, ball1_new_y)
                    new_quadrant = Simulator.__get_quadrant(new_pos, None)
                    new_ball = BallObject(
                        new_pos, ball1_new_vel, ball.diameter, new_quadrant, ball.color
                    )
                    new_balls[new_quadrant].append(new_ball)

        if len(collision_balls) > 0:
            for pair in collision_balls:
                reversed_pair = tuple(reversed(pair))
                if reversed_pair in collision_balls:
                    collision_balls.remove(reversed_pair)

                ball1 = pair[0]
                ball2 = pair[1]

                ball1_new_vel = Simulator.__ball_to_ball_physics(ball1, ball2)
                ball2_new_vel = Simulator.__ball_to_ball_physics(ball2, ball1)

                ball1_new_x = ball1.position[0] + (ball1_new_vel.x * self.time_step)
                ball1_new_y = ball1.position[1] + (ball1_new_vel.y * self.time_step)

                ball2_new_x = ball2.position[0] + (ball2_new_vel.x * self.time_step)
                ball2_new_y = ball2.position[1] + (ball2_new_vel.y * self.time_step)

                new_pos1 = (ball1_new_x, ball1_new_y)
                new_pos2 = (ball2_new_x, ball2_new_y)

                new_quadrant1 = Simulator.__get_quadrant(new_pos1, None)
                new_balls[new_quadrant1].append(
                    BallObject(
                        new_pos1,
                        ball1_new_vel,
                        ball1.diameter,
                        new_quadrant1,
                        ball1.color,
                    )
                )

                new_quadrant2 = Simulator.__get_quadrant(new_pos2, None)
                new_balls[new_quadrant2].append(
                    BallObject(
                        new_pos2,
                        ball2_new_vel,
                        ball2.diameter,
                        new_quadrant2,
                        ball2.color,
                    )
                )

        if self.debug:
            print("Ball movement complete.")
            print(
                f"Number of balls: {sum(len(self.balls[quadrant]) for quadrant in self.balls)}"
            )
            print(f"Number of expected balls: {self.num_of_balls}")
        del self.balls
        self.balls = new_balls

    def __generate_balls(self) -> None:
        """Generates the balls upon starting the simulation."""

        def generate_position(d: int) -> tuple[float, float]:
            return random.uniform(
                -self.window.width + d / 2, self.window.width - d / 2
            ), random.uniform(-self.window.height + d / 2, self.window.height - d / 2)

        for ball_count in range(self.num_of_balls):
            # Generate a random position within the window
            # such that ball is always drawn in window
            # and is not overlapping any other balls
            position_found = False
            position = (0.0, 0.0)
            quadrant = 0
            diameter = 0
            while not position_found:
                diameter = random.randint(10, 15)
                temp_position = generate_position(diameter)
                temp_quadrant = Simulator.__get_quadrant(temp_position, None)
                if ball_count == 0:
                    if self.debug:
                        print("First ball position generated.")
                    position = temp_position
                    quadrant = temp_quadrant
                    position_found = True

                elif ball_count > 0:
                    closest_ball = Simulator.__closest_ball(
                        temp_position,
                        [
                            ball
                            for quadrant in self.balls
                            for ball in self.balls[quadrant]
                        ],
                        self.search_dist,
                    )

                    if closest_ball is None:
                        if self.debug:
                            print("No nearby balls detected, ball position generated.")
                        position = temp_position
                        quadrant = temp_quadrant
                        position_found = True

                    elif closest_ball is not None:
                        if self.debug:
                            print(f"Closest ball: {closest_ball}.")

                        if Simulator.__detect_collision(
                            ball1_position=temp_position,
                            ball1_radius=diameter / 2,
                            ball2=closest_ball.position,
                            ball2_radius=closest_ball.radius,
                        ):
                            if self.debug:
                                print(
                                    "Ball collision detected, generating new position."
                                )
                            continue

                        else:
                            if self.debug:
                                print(
                                    "No ball collision detected, ball position generated."
                                )
                            position = temp_position
                            quadrant = temp_quadrant
                            position_found = True

            # Generate a random x speed and y speed
            speed_x = random.uniform(-20, 20)
            speed_y = random.uniform(-20, 20)
            velocity = Vector2D(speed_x, speed_y)

            # Create a new ball object with the random position, velocity, diameter, and color
            new_ball = BallObject(position, velocity, diameter, quadrant, color=None)

            # Add the new ball to its quadrant list
            self.balls[quadrant].append(new_ball)

    def __wall_collision(self, b: BallObject) -> Vector2D:
        """
        Determines the new velocity of a ball after a collision with a wall.

        Parameters
        ----------
        b
            The ball object to check for wall collisions.
        Returns
        -------
        Vector2D
            The new velocity of the ball after the collision with the wall.

        Raises
        ------
        TypeError
            If `b` is not an instance of `BallObject`.
        """

        if not isinstance(b, BallObject):
            raise TypeError("b parameter must be a BallObject.")

        x = b.position[0]
        y = b.position[1]
        new_speed_x = b.velocity.x
        new_speed_y = b.velocity.y

        if x + b.radius >= self.window.width or x - b.radius <= -self.window.width:
            new_speed_x *= -1

        if y + b.radius >= self.window.height or y - b.radius <= -self.window.height:
            new_speed_y *= -1

        return Vector2D(new_speed_x, new_speed_y)

    def __draw_all_balls(self) -> None:
        """Draws all balls in the window."""

        for b in [ball for quadrant in self.balls for ball in self.balls[quadrant]]:
            self.window.draw_ball(b.position, b.diameter, b.color)
