import numpy as np
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize


class CollaborativeFilter:
    def __init__(self, movie_ids, ratings):
        movie_row = {mid: i for i, mid in enumerate(movie_ids)}
        user_col, users = ratings.userId.factorize(sort=True)
        item_row = ratings.movieId.map(movie_row).to_numpy(dtype=int)
        shape = (len(movie_ids), len(users))
        # A rating of 3 carries no directional preference, but counts as an observation.
        values = ratings.rating.to_numpy(dtype=np.float32) - 3.0
        self.support = csr_matrix((np.ones(len(values), dtype=np.int32), (item_row, user_col)), shape=shape)
        self.matrix = normalize(csr_matrix((values, (item_row, user_col)), shape=shape))
        self.counts = self.support.getnnz(axis=1)
        self.norm_present = np.asarray(self.matrix.multiply(self.matrix).sum(axis=1)).ravel() > 0

    def against(self, seed):
        overlap = (self.support @ self.support[seed].T).toarray().ravel()
        available = ((self.counts >= 3) & (self.counts[seed] >= 3) & (overlap >= 2)
                     & self.norm_present & self.norm_present[seed])
        cosine = (self.matrix @ self.matrix[seed].T).toarray().ravel()
        # Shrink weak overlap and use positive agreement for similar-film retrieval.
        scores = np.maximum(cosine, 0) * overlap / (overlap + 5)
        return np.where(available, scores, 0), available

