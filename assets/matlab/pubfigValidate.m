function report = pubfigValidate(fig, cfg)
%PUBFIGVALIDATE Repair safe style issues and report semantic QA warnings.

if nargin < 1 || isempty(fig)
    fig = gcf;
end
if nargin < 2 || isempty(cfg)
    cfg = pubfigConfig("ieee-column", "ggsci-aaas");
end

pubfigApply(fig, cfg);
report = struct();
report.Profile = cfg.Profile;
report.Palette = cfg.Palette;
report.Language = cfg.Language;
report.Fixed = { ...
    'Applied figure dimensions and background.', ...
    'Applied typography, semantic text sizes, and interpreter settings.', ...
    'Applied deterministic colors, line styles, marker policy, and line widths.', ...
    'Applied axes, legend, colorbar, and paper export settings.'};
report.Warnings = {};
report.Errors = {};

report.Warnings = [report.Warnings, fontAvailabilityWarnings(cfg)];

axesHandles = findall(fig, 'Type', 'axes');
for a = 1:numel(axesHandles)
    ax = axesHandles(a);
    if strcmpi(string(getTag(ax)), "pubfig-preserve")
        continue;
    end
    axisName = sprintf('axes %d', a);
    xLabel = originalText(ax.XLabel, 'String');
    yLabel = originalText(ax.YLabel, 'String');
    if labelIsEmpty(xLabel)
        report.Warnings{end+1} = sprintf('%s has no x-axis label.', axisName); %#ok<AGROW>
    elseif mayOmitUnit(xLabel, cfg.Language)
        report.Warnings{end+1} = sprintf('%s x-axis label may omit units; verify scientific intent.', axisName); %#ok<AGROW>
    end
    if labelIsEmpty(yLabel)
        report.Warnings{end+1} = sprintf('%s has no y-axis label.', axisName); %#ok<AGROW>
    elseif mayOmitUnit(yLabel, cfg.Language)
        report.Warnings{end+1} = sprintf('%s y-axis label may omit units; verify scientific intent.', axisName); %#ok<AGROW>
    end

    seriesCount = countStyledSeries(ax);
    if seriesCount > 12
        report.Warnings{end+1} = sprintf('%s contains %d styled series; consider splitting the panel.', axisName, seriesCount); %#ok<AGROW>
    end
    if isCrowded(ax)
        report.Warnings{end+1} = sprintf('%s has large text insets and may be crowded at final size.', axisName); %#ok<AGROW>
    end
end

legends = findall(fig, 'Type', 'legend');
for k = 1:numel(legends)
    count = legendEntryCount(legends(k));
    if count > 8
        report.Warnings{end+1} = sprintf('Legend %d has %d entries; consider direct labels or multiple panels.', k, count); %#ok<AGROW>
    end
end

report.Passed = isempty(report.Errors);
end

function tf = labelIsEmpty(label)
parts = strtrim(string(label));
tf = isempty(parts) || all(strlength(parts) == 0);
end

function tf = mayOmitUnit(label, language)
text = strtrim(char(join(string(label), ' ')));
% Ignore the font switches inserted for mixed CJK/Latin TeX text.
text = regexprep(text, '\\fontname\{[^}]*\}', '');
if isempty(text)
    tf = false;
    return;
end
lowerText = lower(text);
if strcmpi(language, 'zh') && containsCjkText(text) && ...
        ~isempty(regexp(text, '/\s*[^/\s]+', 'once'))
    tf = false;
    return;
end
dimensionlessWords = {'index','count','probability','ratio','fraction','normalized','per unit','p.u.','pu'};
tf = isempty(regexp(text, '[\(\[][^\)\]]+[\)\]]', 'once'));
for k = 1:numel(dimensionlessWords)
    if contains(lowerText, dimensionlessWords{k})
        tf = false;
        break;
    end
end
end

function value = originalText(obj, propertyName)
value = obj.(propertyName);
sourceKey = ['pubfigSource_' propertyName];
appliedKey = ['pubfigApplied_' propertyName];
if isappdata(obj, sourceKey) && isappdata(obj, appliedKey) && ...
        isequaln(value, getappdata(obj, appliedKey))
    value = getappdata(obj, sourceKey);
end
end

function tf = containsCjkText(value)
text = char(join(string(value(:)), ' '));
code = double(text);
tf = any((code >= hex2dec('3400') & code <= hex2dec('4DBF')) | ...
    (code >= hex2dec('4E00') & code <= hex2dec('9FFF')) | ...
    (code >= hex2dec('F900') & code <= hex2dec('FAFF')));
end

function warnings = fontAvailabilityWarnings(cfg)
warnings = {};
try
    availableFonts = listfonts();
catch
    warnings = {'MATLAB could not verify the configured font families; rendered font substitution cannot be ruled out.'};
    return;
end
if ~fontIsAvailable(cfg.FontName, availableFonts)
    warnings{end+1} = sprintf('Configured Latin font ''%s'' is not in MATLAB listfonts; MATLAB may substitute another font.', cfg.FontName); %#ok<AGROW>
end
if ~fontIsAvailable(cfg.CjkFontName, availableFonts)
    warnings{end+1} = sprintf('Configured CJK font ''%s'' is not in MATLAB listfonts; MATLAB may substitute another font.', cfg.CjkFontName); %#ok<AGROW>
end
end

function tf = fontIsAvailable(requested, availableFonts)
tf = any(strcmpi(availableFonts, requested));
if tf
    return;
end
songti = char([23435 20307]);
if strcmpi(requested, 'SimSun') || strcmp(requested, songti)
    tf = any(strcmpi(availableFonts, 'SimSun')) || any(strcmp(availableFonts, songti));
end
end

function count = countStyledSeries(ax)
types = {'line','stair','errorbar','scatter','bar','area','histogram','stem'};
children = ax.Children;
count = 0;
for k = 1:numel(children)
    if strcmpi(string(getTag(children(k))), "pubfig-preserve")
        continue;
    end
    try
        if any(strcmpi(children(k).Type, types))
            count = count + 1;
        end
    catch
    end
end
end

function tf = isCrowded(ax)
oldUnits = ax.Units;
cleanup = onCleanup(@() set(ax, 'Units', oldUnits)); %#ok<NASGU>
ax.Units = 'normalized';
inset = ax.TightInset;
pos = ax.Position;
tf = (inset(1) + inset(3) > 0.45 * max(pos(3), eps)) || ...
     (inset(2) + inset(4) > 0.45 * max(pos(4), eps));
end

function count = legendEntryCount(lgd)
count = 0;
try
    labels = string(lgd.String);
    count = numel(labels);
catch
end
end

function value = getTag(obj)
value = '';
if isprop(obj, 'Tag')
    value = obj.Tag;
end
end
