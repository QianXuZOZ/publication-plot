function cfg = pubfigConfig(profile, palette, varargin)
%PUBFIGCONFIG Build a deterministic IEEE/MDPI publication-figure config.

if nargin < 1 || isempty(profile)
    profile = "ieee-column";
end
if nargin < 2 || isempty(palette)
    palette = "ggsci-aaas";
end

p = inputParser;
p.FunctionName = mfilename;
addParameter(p, 'Width', [], @(x) isempty(x) || (isnumeric(x) && isscalar(x) && x > 0));
addParameter(p, 'Height', [], @(x) isempty(x) || (isnumeric(x) && isscalar(x) && x > 0));
addParameter(p, 'AspectRatio', 0.62, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'FontName', 'Times New Roman', @(x) ischar(x) || isstring(x));
addParameter(p, 'CjkFontName', 'SimSun', @(x) ischar(x) || isstring(x));
addParameter(p, 'Language', 'zh', @(x) any(strcmpi(string(x), ["en", "zh"])));
addParameter(p, 'Interpreter', 'tex', @(x) any(strcmpi(string(x), ["latex", "tex", "none"])));
addParameter(p, 'StrictTimes', false, @(x) islogical(x) && isscalar(x));
addParameter(p, 'FontSize', 9, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'TitleFontSize', 10, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'XLabelFontSize', 9, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'YLabelFontSize', 9, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'ZLabelFontSize', 9, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'LegendFontSize', 8, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'ColorbarFontSize', 9, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'LineWidth', 1.25, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'AxesLineWidth', 0.75, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'MarkerSize', 5, @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'AddMarkers', false, @(x) islogical(x) && isscalar(x));
addParameter(p, 'Resolution', 600, @(x) isnumeric(x) && isscalar(x) && x >= 72);
addParameter(p, 'BackgroundColor', [1 1 1], @(x) isnumeric(x) && numel(x) == 3 && all(x >= 0) && all(x <= 1));
addParameter(p, 'Grid', 'off', @(x) any(strcmpi(string(x), ["on", "off"])));
parse(p, varargin{:});
o = p.Results;

[profileName, widthInches] = normalizeProfile(profile);
if ~isempty(o.Width)
    widthInches = o.Width;
end
heightInches = widthInches * o.AspectRatio;
if ~isempty(o.Height)
    heightInches = o.Height;
end

[paletteName, colors] = frozenPalette(palette);
interpreter = char(lower(string(o.Interpreter)));
if o.StrictTimes
    interpreter = 'tex';
end

cfg = struct();
cfg.Profile = profileName;
cfg.Palette = paletteName;
cfg.Width = widthInches;
cfg.Height = heightInches;
cfg.Units = 'inches';
cfg.AspectRatio = o.AspectRatio;
cfg.FontName = char(o.FontName);
cfg.CjkFontName = resolveCjkFontName(char(o.CjkFontName));
cfg.Language = char(lower(string(o.Language)));
cfg.Interpreter = interpreter;
cfg.StrictTimes = o.StrictTimes;
cfg.FontSize = o.FontSize;
cfg.TitleFontSize = o.TitleFontSize;
cfg.XLabelFontSize = o.XLabelFontSize;
cfg.YLabelFontSize = o.YLabelFontSize;
cfg.ZLabelFontSize = o.ZLabelFontSize;
cfg.LegendFontSize = o.LegendFontSize;
cfg.ColorbarFontSize = o.ColorbarFontSize;
cfg.LineWidth = o.LineWidth;
cfg.AxesLineWidth = o.AxesLineWidth;
cfg.MarkerSize = o.MarkerSize;
cfg.AddMarkers = o.AddMarkers;
cfg.Resolution = o.Resolution;
cfg.BackgroundColor = reshape(o.BackgroundColor, 1, 3);
cfg.Grid = char(lower(string(o.Grid)));
cfg.Colors = colors;
cfg.LineStyles = {'-', '--', ':', '-.'};
cfg.Markers = {'o', 's', '^', 'd', 'v', '>', '<', 'p'};
cfg.ReferenceColor = [0.35 0.35 0.35];
cfg.ReferenceLineStyle = '--';
cfg.ReferenceLineWidth = 0.9;
cfg.DefaultFormats = {'svg', 'png', 'pdf'};
end

function fontName = resolveCjkFontName(requestedFont)
fontName = requestedFont;
if ~strcmpi(strtrim(requestedFont), 'SimSun')
    return;
end
persistent availableFonts
if isempty(availableFonts)
    try
        availableFonts = listfonts();
    catch
        availableFonts = {};
    end
end
if any(strcmpi(availableFonts, 'SimSun'))
    fontName = 'SimSun';
elseif any(strcmp(availableFonts, char([23435 20307])))
    % Some Windows MATLAB builds expose the installed SimSun family as 宋体.
    fontName = char([23435 20307]);
end
end

function [name, width] = normalizeProfile(profile)
key = lower(strrep(strrep(char(string(profile)), '_', '-'), ' ', '-'));
switch key
    case {'ieee-column', 'ieee-single', 'ieee-one-column'}
        name = 'ieee-column';
        width = 3.5;
    case {'ieee-wide', 'ieee-double', 'ieee-two-column'}
        name = 'ieee-wide';
        width = 7.16;
    case {'mdpi-column', 'mdpi-main', 'mdpi-single'}
        name = 'mdpi-column';
        width = 13.86 / 2.54;
    case {'mdpi-wide', 'mdpi-full'}
        name = 'mdpi-wide';
        width = 18.47 / 2.54;
    otherwise
        error('pubfigConfig:UnknownProfile', 'Unknown publication profile: %s', key);
end
end

function [name, colors] = frozenPalette(palette)
[colors, canonicalName] = pubfigPalette(palette);
name = canonicalName;
end
