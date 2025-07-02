from math import atan2, sqrt


class Vector2D:
    """
    A two-dimensional vector with Cartesian coordinates.

    Parameters
    ----------
    x: int or float
        The x component of the vector.
    y: int or float
        The y component of the vector.

    Raises
    ------
    TypeError
        If `x` or `y` is not an integer or float.
    """

    def __init__(self, x: int | float, y: int | float) -> None:
        if not all(isinstance(i, (int, float)) for i in (x, y)):
            raise TypeError("Vector components must be integers or floats")
        self.x, self.y = x, y

    def __str__(self) -> str:
        """
        Human-readable string representation of the vector.

        Returns
        -------
        str
            A string representation of the vector in the form "(xi, yj)".
        """

        return f"({self.x}i, {self.y}j)"

    def __repr__(self) -> str:
        """
        Unambiguous string representation of the vector.

        Returns
        -------
        str
            A string representation of the vector in the form "(x, y)".
        """

        return repr((self.x, self.y))

    def dot(self, other: "Vector2D") -> float:
        """
        The scalar (dot) product of self and other.

        Parameters
        ----------
        other
            The other vector to compute the dot product with.

        Returns
        -------
        float
            The dot product of the two vectors.

        Raises
        ------
        TypeError
            If `other` is not a `Vector2D` object.
        """

        if not isinstance(other, Vector2D):
            raise TypeError("Can only take dot product of two Vector2D objects")
        return self.x * other.x + self.y * other.y

    # Alias the __matmul__ method to dot so we can use a @ b as well as a.dot(b).
    __matmul__ = dot

    def __sub__(self, other: "Vector2D") -> "Vector2D":
        """
        Vector subtraction.

        Parameters
        ----------
        other
            The other vector to subtract from self.

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the result of the subtraction.

        Raises
        ------
        TypeError
            If `other` is not a `Vector2D` object.
        """

        if not isinstance(other, Vector2D):
            raise TypeError("Can only subtract two Vector2D objects")
        return Vector2D(self.x - other.x, self.y - other.y)

    def __add__(self, other: "Vector2D") -> "Vector2D":
        """
        Vector addition.

        Parameters
        ----------
        other
            The other vector to add to self.

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the result of the addition.

        Raises
        ------
        TypeError
            If `other` is not a `Vector2D` object.
        """

        if not isinstance(other, Vector2D):
            raise TypeError("Can only add two Vector2D objects")
        return Vector2D(self.x + other.x, self.y + other.y)

    def __mul__(self, scalar: int | float) -> "Vector2D":
        """
        Multiplication of a vector by a scalar.

        Parameters
        ----------
        scalar
            The scalar to multiply the vector by.

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the result of the multiplication.

        Raises
        ------
        NotImplementedError
            If `scalar` is not an integer or float.
        """

        if isinstance(scalar, (int, float)):
            return Vector2D(self.x * scalar, self.y * scalar)
        raise NotImplementedError("Can only multiply Vector2D by a scalar")

    def __rmul__(self, scalar: int | float) -> "Vector2D":
        """
        Multiplication of a vector by a scalar.

        Parameters
        ----------
        scalar
            The scalar to multiply the vector by.

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the result of the multiplication.

        Raises
        NotImplementedError
            If `scalar` is not an integer or float.
        """

        if isinstance(scalar, (int, float)):
            return Vector2D(self.x * scalar, self.y * scalar)
        raise NotImplementedError("Can only multiply Vector2D by a scalar")

    def __neg__(self) -> "Vector2D":
        """
        Negation of the vector (invert through origin.)

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the negated vector.
        """

        return Vector2D(-self.x, -self.y)

    def __truediv__(self, scalar: int | float) -> "Vector2D":
        """
        True division of the vector by a scalar.

        Parameters
        ----------
        scalar
            The scalar to divide the vector by.

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the result of the division.

        Raises
        ------
        NotImplementedError
            If `scalar` is not an integer or float.
        """

        if isinstance(scalar, (int, float)):
            return Vector2D(self.x / scalar, self.y / scalar)
        raise NotImplementedError("Can only divide Vector2D by a scalar")

    def __mod__(self, scalar: int | float) -> "Vector2D":
        """
        One way to implement modulus operation: for each component.

        Parameters
        ----------
        scalar
            The scalar to take the modulus with.

        Returns
        -------
        Vector2D
            A new `Vector2D` object representing the result of the modulus operation.

        Raises
        ------
        NotImplementedError
            If `scalar` is not an integer or float.
        """

        if isinstance(scalar, (int, float)):
            return Vector2D(self.x % scalar, self.y % scalar)
        raise NotImplementedError("Can only take modulus of Vector2D by a scalar")

    def __abs__(self) -> float:
        """
        Absolute value (magnitude) of the vector.

        Returns
        -------
        float
            The magnitude of the vector.
        """

        return sqrt(pow(self.x, 2) + pow(self.y, 2))

    def distance_to(self, other: "Vector2D") -> float:
        """
        The distance between vectors self and other.

        Parameters
        ----------
        other
            The other vector to compute the distance to.

        Returns
        -------
        float
            The distance between the two vectors.

        Raises
        ------
        TypeError
            If `other` is not a `Vector2D` object.
        """

        if not isinstance(other, Vector2D):
            raise TypeError("Can only take distance between two Vector2D objects")
        else:
            return abs(self - other)

    def to_polar(self) -> tuple[float, float]:
        """
        Return the vector's components in polar coordinates.

        Returns
        -------
        tuple[float, float]
            A tuple containing the magnitude and angle (in radians) of the vector.
        """
        return abs(self), atan2(self.y, self.x)
