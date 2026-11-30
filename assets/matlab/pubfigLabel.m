function label = pubfigLabel(name, unit, language)
%PUBFIGLABEL Format an already-localized semantic name and optional unit.
%   LABEL = PUBFIGLABEL(NAME, UNIT, LANGUAGE) preserves NAME and UNIT.
%   English labels use 'name (unit)'; Chinese labels use 'name/unit'.
%   LANGUAGE defaults to 'zh'; use 'en' for English formatting.

if nargin < 1
    error('pubfigLabel:MissingName', 'Provide a non-empty semantic name.');
end
if nargin < 2
    unit = '';
end
if nargin < 3 || isempty(language)
    language = 'zh';
end
name = normalizeTextScalar(name, 'Name');
unit = normalizeTextScalar(unit, 'Unit');
language = lower(normalizeTextScalar(language, 'Language'));
name = strtrim(name);
unit = strtrim(unit);
if isempty(strtrim(name))
    error('pubfigLabel:MissingName', 'Provide a non-empty semantic name.');
end
if ~any(strcmp(language, {'en','zh'}))
    error('pubfigLabel:UnsupportedLanguage', ...
        'Unsupported language ''%s''. Use ''en'' or ''zh''.', language);
end

if isempty(unit)
    label = name;
elseif strcmp(language, 'zh')
    label = [name '/' unit];
else
    label = [name ' (' unit ')'];
end
end

function value = normalizeTextScalar(value, argumentName)
if ischar(value) && isempty(value)
    return;
end
if ~(ischar(value) || (isstring(value) && isscalar(value))) || ...
        (ischar(value) && size(value, 1) ~= 1)
    error('pubfigLabel:InvalidText', '%s must be a text scalar.', argumentName);
end
value = char(value);
end
