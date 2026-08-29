class AIController():
    def get_action(self, state):
        print(state)
        print(
            state["speed"]
        )

        return {
            "throttle": 1.0,
            "steering": 0.0,
            "brake": 0.0
        }

    def act(self, state):
        weights = [-3, -2, -1, 0, 1, 2, 3]
        resolweighted = 0
        sensors = state["sensors"]

        for i in range(7):
            valsens = sensors[i]
            valweig = weights[i]

            resolweighted = resolweighted + valsens * valweig

        # we want this shit to become 0 < n < 1 so:
        finalresol = resolweighted / 6.0 # or 7?

        # if finalresol > 0.0: goright
        # if finalresol = 0.0: center
        # if finalresol < 0.0: left