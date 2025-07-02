import pickle

from ball import BallObject


def save_to_file(balls: dict[int, list[BallObject]], filename: str) -> None:
    """
    Save the balls to a file using pickle.

    Parameters
    ----------
    balls
        A dictionary where keys are quadrant indices (0-3) and values are lists of BallObjects.
    filename
        The name of the file to save the balls to.
    """

    if not isinstance(balls, dict):
        raise TypeError("balls must be a dictionary")

    with open(filename, "wb") as f:
        for quadrant in balls.keys():
            pickle.dump(balls[quadrant], f)


def load_from_file(filename: str) -> dict[int, list[BallObject]]:
    """
    Load balls from a file using pickle.

    Parameters
    ----------
    filename
        The name of the file to load the balls from.

    Returns
    -------
    dict[int, list[BallObject]]
        A dictionary where keys are quadrant indices (0-3) and values are lists of BallObjects.

    Raises
    ------
    TypeError
        If the filename is not a string.
    """

    if not isinstance(filename, str):
        raise TypeError("Filename must be a string")
    with open(filename, "rb") as f:
        balls = {}
        for i in range(4):
            try:
                balls[i] = pickle.load(f)
            except EOFError:
                break
    print("Loaded balls from file successfully.")
    return balls
