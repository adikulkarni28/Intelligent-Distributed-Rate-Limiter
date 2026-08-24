from collections import defaultdict, deque
from datetime import datetime, timedelta


class MLDetector:
    """
    Lightweight intelligent traffic detector.

    Tracks recent requests per client and determines:
    - Recent request count
    - Risk score
    - Suspicious traffic
    - Burst detection
    - Traffic reason
    """

    def __init__(
        self,
        history_size=50,
        burst_threshold=10,
        suspicious_score=0.70,
        analysis_window=10
    ):
        self.history_size = history_size
        self.burst_threshold = burst_threshold
        self.suspicious_score = suspicious_score
        self.analysis_window = analysis_window

        # Stores request timestamps for each client.
        self.request_history = defaultdict(
            lambda: deque(maxlen=self.history_size)
        )

    # =========================================================
    # RECORD REQUEST
    # =========================================================

    def record_request(self, client_id):
        """
        Record a request and immediately analyze the client.
        """

        now = datetime.now()

        self.request_history[client_id].append(now)

        return self.analyze(client_id)

    # =========================================================
    # ANALYZE TRAFFIC
    # =========================================================

    def analyze(self, client_id):
        """
        Analyze the client's recent traffic.

        Returns a consistent dictionary that the API dashboard
        can safely consume.
        """

        history = self.request_history.get(
            client_id,
            []
        )

        # -----------------------------------------------------
        # NO HISTORY
        # -----------------------------------------------------

        if not history:

            return {
                "client_id": client_id,
                "suspicious": False,
                "score": 0.0,
                "recent_requests": 0,
                "reason": "No request history",
                "burst_detected": False
            }

        # -----------------------------------------------------
        # CURRENT TIME
        # -----------------------------------------------------

        now = datetime.now()

        # -----------------------------------------------------
        # RECENT REQUESTS
        # -----------------------------------------------------

        recent_requests = [
            timestamp
            for timestamp in history
            if now - timestamp
            <= timedelta(
                seconds=self.analysis_window
            )
        ]

        request_count = len(
            recent_requests
        )

        # -----------------------------------------------------
        # RISK SCORE
        # -----------------------------------------------------

        if self.burst_threshold <= 0:
            score = 0.0

        else:
            score = min(
                request_count
                / self.burst_threshold,
                1.0
            )

        # -----------------------------------------------------
        # SUSPICIOUS TRAFFIC
        # -----------------------------------------------------

        suspicious = (
            score >= self.suspicious_score
        )

        # -----------------------------------------------------
        # BURST DETECTION
        # -----------------------------------------------------

        burst_detected = (
            request_count
            >= self.burst_threshold
        )

        # -----------------------------------------------------
        # TRAFFIC REASON
        # -----------------------------------------------------

        if burst_detected:

            reason = (
                "Abnormally high request burst"
            )

        elif suspicious:

            reason = (
                "Suspicious request activity"
            )

        elif request_count >= 5:

            reason = (
                "Elevated request activity"
            )

        else:

            reason = (
                "Normal traffic"
            )

        # -----------------------------------------------------
        # RETURN ANALYSIS
        # -----------------------------------------------------

        return {
            "client_id": client_id,

            "suspicious": suspicious,

            "score": round(
                score,
                2
            ),

            "recent_requests": request_count,

            "reason": reason,

            "burst_detected": burst_detected
        }

    # =========================================================
    # GET CLIENT STATUS
    # =========================================================

    def get_client_status(self, client_id):
        """
        Return the current traffic analysis for a client.
        """

        return self.analyze(
            client_id
        )

    # =========================================================
    # RESET CLIENT
    # =========================================================

    def reset_client(self, client_id):
        """
        Clear traffic history for one client.
        """

        if client_id in self.request_history:

            del self.request_history[
                client_id
            ]

        return {
            "client_id": client_id,
            "message": "Client history reset"
        }

    # =========================================================
    # RESET ALL CLIENTS
    # =========================================================

    def reset_all(self):
        """
        Clear traffic history for every client.
        """

        self.request_history.clear()

        return {
            "message": "All ML detector history reset"
        }