import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer


class ContentFilter:
    def __init__(self, features):
        self.vectorizer = TfidfVectorizer(norm="l2", sublinear_tf=True, dtype=np.float32,
                                          strip_accents="unicode", token_pattern=r"(?u)\b\w\w+\b")
        if any(self.vectorizer.build_analyzer()(text) for text in features):
            self.matrix = self.vectorizer.fit_transform(features).tocsr()
        else:
            self.matrix = csr_matrix((len(features), 0), dtype=np.float32)

    def against(self, seed):
        # A single catalogue-length column. L2-normalized dot products are cosines.
        return (self.matrix @ self.matrix[seed].T).toarray().ravel().clip(0, 1)

