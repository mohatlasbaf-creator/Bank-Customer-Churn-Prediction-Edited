import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score, brier_score_loss

def score_customers(d):
    # Exclude identifiers, gender and country from the scoring model.
    features=['credit_score','age','tenure','balance','products_number','credit_card','active_member','estimated_salary']
    x=d[features]; y=d.churn
    model=HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=2,random_state=42)
    cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=42)
    p=cross_val_predict(model,x,y,cv=cv,method='predict_proba',n_jobs=1)[:,1]
    return p, {'auc':roc_auc_score(y,p),'brier':brier_score_loss(y,p)}
