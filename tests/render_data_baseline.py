"""Generate a fixed scientific data figure against a selected helper version."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument('helper', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
sys.path.insert(0,str(args.helper))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pubfig import Config, publication_style, format_label, export_figure

cfg=Config()
with publication_style(cfg):
    fig,ax=plt.subplots(layout='constrained')
    x=np.linspace(-1,5,151)
    for index in range(6):
        ax.plot(x,np.sin(x+.2*index)*(.9-.08*index),label=f'工况 {index+1}')
    ax.set_xlabel(format_label('时间','ms'))
    ax.set_ylabel(format_label('电流','kA'))
    ax.set_title('数据图兼容性')
    ax.legend(loc='upper right')
    paths=export_figure(fig,args.output/'figure',cfg,generator=__file__)
plt.close(fig)
png=args.output/'figure.png'
print(json.dumps({'png_sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'files':[p.name for p in paths]}))
