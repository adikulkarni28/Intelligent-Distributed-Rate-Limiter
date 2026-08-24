import redis


class RateLimiter:

    def __init__(
        self,
        limit=5,
        window=60,
        redis_host="localhost",
        redis_port=6379
    ):

        self.limit = int(limit)
        self.window = int(window)

        self.redis = redis.Redis(
            host=redis_host,
            port=redis_port,
            decode_responses=True
        )

        self.script = self.redis.register_script(
            """
            local current = redis.call("GET", KEYS[1])

            if not current then

                redis.call(
                    "SET",
                    KEYS[1],
                    1,
                    "EX",
                    ARGV[1]
                )

                return 1
            end

            current = tonumber(current)

            if current >= tonumber(ARGV[2]) then
                return -1
            end

            current = redis.call(
                "INCR",
                KEYS[1]
            )

            return current
            """
        )

    def _get_key(self, client_id):

        return f"rate_limit:{client_id}"

    def check(self, client_id):

        key = self._get_key(client_id)

        result = self.script(
            keys=[key],
            args=[
                self.window,
                self.limit
            ]
        )

        result = int(result)

        # Limit already reached
        if result == -1:
            return False, 0

        # Request allowed
        remaining = self.limit - result

        return True, remaining

    def get_current_count(self, client_id):

        key = self._get_key(client_id)

        value = self.redis.get(key)

        if value is None:
            return 0

        return int(value)

    def get_remaining(self, client_id):

        current = self.get_current_count(client_id)

        remaining = self.limit - current

        if remaining < 0:
            return 0

        return remaining

    def reset(self, client_id):

        key = self._get_key(client_id)

        self.redis.delete(key)

    def is_redis_connected(self):

        try:

            self.redis.ping()

            return True

        except Exception:

            return False