import numpy as np

class RLAgent:
    def __init__(self, state_dims, action_size):
        self.state_dims = state_dims # e.g., (10, 10, 10)
        self.state_size = np.prod(state_dims)
        self.action_size = action_size

        self.q_table = np.zeros(state_dims + (action_size,))
        self.learning_rate = 0.1
        self.discount_factor = 0.95
        self.epsilon = 1.0
        self.epsilon_decay = 0.995
        self.epsilon_min = 0.01

    def choose_action(self, state_features):
        if np.random.rand() <= self.epsilon:
            return np.random.choice(self.action_size)
        return np.argmax(self.q_table[state_features])

    def learn(self, state_features, action, reward, next_state_features, done):
        old_value = self.q_table[state_features][action]
        next_max = np.max(self.q_table[next_state_features]) if not done else 0

        new_value = (1 - self.learning_rate) * old_value + self.learning_rate * (reward + self.discount_factor * next_max)
        self.q_table[state_features][action] = new_value

        if done and self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay

    def load_model(self, path='tetris_model.npy'):
        self.q_table = np.load(path)
        self.epsilon = self.epsilon_min

    def save_model(self, path='tetris_model.npy'):
        np.save(path, self.q_table)

    def train(self, env, episodes=1000):
        for e in range(episodes):
            env.reset()
            state_features = env.get_state_features()

            done = False
            while not done:
                action = self.choose_action(state_features)
                _, reward, done = env.step(action)

                next_state_features = env.get_state_features()

                self.learn(state_features, action, reward, next_state_features, done)
                state_features = next_state_features

            if e % 100 == 0:
                print(f"Episode {e}/{episodes} completed.")
                self.save_model()
